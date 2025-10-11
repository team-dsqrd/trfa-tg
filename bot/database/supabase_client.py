"""
Supabase client wrapper for TheRedFlagApp bot.
"""

from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta
import json
import asyncio
from functools import wraps

try:
    from supabase import create_client, Client
    from postgrest.exceptions import APIError
    SUPABASE_AVAILABLE = True
except ImportError:
    # Fallback if Supabase isn't available
    SUPABASE_AVAILABLE = False
    create_client = None
    Client = None
    APIError = Exception
import structlog

from bot.config import settings


logger = structlog.get_logger()


class SupabaseClient:
    """Wrapper for Supabase operations."""
    
    def __init__(self):
        """Initialize Supabase client."""
        self.client: Optional[Client] = None
        self.service_client: Optional[Client] = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize both public and service clients."""
        try:
            if not SUPABASE_AVAILABLE:
                logger.warning("Supabase client not available, falling back to memory client")
                return

            # Public client (for normal operations)
            self.client = create_client(
                settings.supabase_url,
                settings.supabase_key
            )
            logger.info("Supabase public client initialized")

            # Service client (for admin operations) if service key provided
            if settings.supabase_service_key:
                self.service_client = create_client(
                    settings.supabase_url,
                    settings.supabase_service_key
                )
                logger.info("Supabase service client initialized")
        except Exception as e:
            logger.error("Failed to initialize Supabase clients", error=str(e))
            raise
    
    def get_client(self, use_service_role: bool = False) -> Client:
        """
        Get appropriate Supabase client.
        
        Args:
            use_service_role: Whether to use service role client
            
        Returns:
            Supabase client instance
        """
        if use_service_role and self.service_client:
            return self.service_client
        return self.client
    
    async def upsert_user(self, user_data: Dict[str, Any]) -> Optional[Dict]:
        """
        Insert or update user in Supabase.
        
        Args:
            user_data: User data dictionary
            
        Returns:
            User record or None if failed
        """
        try:
            response = self.client.table('users').upsert(
                user_data,
                on_conflict='telegram_id'
            ).execute()
            
            if response.data:
                logger.info(
                    "User upserted in Supabase",
                    telegram_id=user_data.get('telegram_id')
                )
                return response.data[0]
            return None
            
        except APIError as e:
            logger.error(
                "Failed to upsert user in Supabase",
                error=str(e),
                user_data=user_data
            )
            return None
    
    async def get_user(self, telegram_id: int) -> Optional[Dict]:
        """
        Get user from Supabase.
        
        Args:
            telegram_id: Telegram user ID
            
        Returns:
            User record or None if not found
        """
        try:
            response = self.client.table('users').select("*").eq(
                'telegram_id', telegram_id
            ).single().execute()
            
            return response.data
            
        except APIError as e:
            if "No rows found" not in str(e):
                logger.error(
                    "Failed to get user from Supabase",
                    error=str(e),
                    telegram_id=telegram_id
                )
            return None
    
    async def save_analysis(self, analysis_data: Dict[str, Any]) -> Optional[Dict]:
        """
        Save analysis to Supabase.
        
        Args:
            analysis_data: Analysis data dictionary
            
        Returns:
            Analysis record or None if failed
        """
        try:
            response = self.client.table('analyses').insert(
                analysis_data
            ).execute()
            
            if response.data:
                logger.info(
                    "Analysis saved to Supabase",
                    analysis_id=response.data[0].get('id')
                )
                return response.data[0]
            return None
            
        except APIError as e:
            logger.error(
                "Failed to save analysis to Supabase",
                error=str(e)
            )
            return None
    
    async def get_user_analyses(
        self,
        telegram_id: int,
        limit: int = 10
    ) -> List[Dict]:
        """
        Get user's analysis history from Supabase.
        
        Args:
            telegram_id: Telegram user ID
            limit: Maximum number of results
            
        Returns:
            List of analysis records
        """
        try:
            # First get user ID
            user = await self.get_user(telegram_id)
            if not user:
                return []
            
            response = self.client.table('analyses').select("*").eq(
                'user_id', user['id']
            ).order('created_at', desc=True).limit(limit).execute()
            
            return response.data or []
            
        except APIError as e:
            logger.error(
                "Failed to get user analyses from Supabase",
                error=str(e),
                telegram_id=telegram_id
            )
            return []
    
    async def check_rate_limit(
        self,
        telegram_id: int,
        limit_type: str = "daily"
    ) -> tuple[bool, int]:
        """
        Check rate limit using Supabase.
        
        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit (hourly, daily)
            
        Returns:
            Tuple of (can_proceed, remaining_requests)
        """
        try:
            # Get user to check if premium
            user = await self.get_user(telegram_id)
            if user and user.get('subscription_tier') != 'free':
                return True, 999  # Unlimited for premium
            
            # Determine window
            if limit_type == "daily":
                window_start = datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0
                )
                limit = settings.free_analyses_daily
            else:
                window_start = datetime.utcnow() - timedelta(hours=1)
                limit = settings.rate_limit_per_user_hourly
            
            # Query rate limits
            response = self.client.table('rate_limits').select("*").eq(
                'telegram_id', telegram_id
            ).eq('window_type', limit_type).gte(
                'window_start', window_start.isoformat()
            ).execute()
            
            if response.data:
                total_requests = sum(r['request_count'] for r in response.data)
                remaining = limit - total_requests
                return remaining > 0, max(0, remaining)
            
            return True, limit
            
        except Exception as e:
            logger.error(
                "Failed to check rate limit in Supabase",
                error=str(e),
                telegram_id=telegram_id
            )
            return True, 1
    
    async def record_rate_limit(
        self,
        telegram_id: int,
        limit_type: str = "daily"
    ) -> bool:
        """
        Record usage for rate limiting.
        
        Args:
            telegram_id: Telegram user ID
            limit_type: Type of limit
            
        Returns:
            Success status
        """
        try:
            window_start = datetime.utcnow().replace(
                minute=0, second=0, microsecond=0
            )
            if limit_type == "daily":
                window_start = window_start.replace(hour=0)
            
            # Check if record exists
            response = self.client.table('rate_limits').select("*").eq(
                'telegram_id', telegram_id
            ).eq('window_type', limit_type).eq(
                'window_start', window_start.isoformat()
            ).execute()
            
            if response.data:
                # Update existing
                self.client.table('rate_limits').update({
                    'request_count': response.data[0]['request_count'] + 1
                }).eq('id', response.data[0]['id']).execute()
            else:
                # Create new
                self.client.table('rate_limits').insert({
                    'telegram_id': telegram_id,
                    'window_start': window_start.isoformat(),
                    'window_type': limit_type,
                    'request_count': 1
                }).execute()
            
            return True
            
        except Exception as e:
            logger.error(
                "Failed to record rate limit in Supabase",
                error=str(e),
                telegram_id=telegram_id
            )
            return False
    
    async def update_user_language(self, telegram_id: int, language: str) -> bool:
        """
        Update user's language preference.

        Args:
            telegram_id: Telegram user ID
            language: Language code (en, uk, ru)

        Returns:
            Success status
        """
        try:
            response = self.client.table('users').update(
                {'language': language}
            ).eq('telegram_id', telegram_id).execute()

            if response.data:
                logger.info(
                    "User language updated in Supabase",
                    telegram_id=telegram_id,
                    language=language
                )
                return True
            return False

        except APIError as e:
            logger.error(
                "Failed to update user language in Supabase",
                error=str(e),
                telegram_id=telegram_id
            )
            return False

    async def delete_user_data(self, telegram_id: int) -> bool:
        """
        Delete all user data (GDPR compliance).

        Args:
            telegram_id: Telegram user ID

        Returns:
            Success status
        """
        try:
            # Use service client for deletion if available
            client = self.get_client(use_service_role=True)
            
            # Delete user (cascades to analyses and feedback)
            response = client.table('users').delete().eq(
                'telegram_id', telegram_id
            ).execute()
            
            # Delete rate limits
            client.table('rate_limits').delete().eq(
                'telegram_id', telegram_id
            ).execute()
            
            logger.info("User data deleted from Supabase", telegram_id=telegram_id)
            return True
            
        except Exception as e:
            logger.error(
                "Failed to delete user data from Supabase",
                error=str(e),
                telegram_id=telegram_id
            )
            return False
    
    async def upload_image(
        self,
        image_bytes: bytes,
        file_name: str,
        bucket: str = "temp-images"
    ) -> Optional[str]:
        """
        Upload image to Supabase Storage.
        
        Args:
            image_bytes: Image data
            file_name: Name for the file
            bucket: Storage bucket name
            
        Returns:
            Public URL or None if failed
        """
        try:
            # Upload to storage
            response = self.client.storage.from_(bucket).upload(
                file_name,
                image_bytes,
                {
                    "content-type": "image/jpeg",
                    "cache-control": "max-age=3600"
                }
            )
            
            # Get public URL
            url = self.client.storage.from_(bucket).get_public_url(file_name)
            
            logger.info("Image uploaded to Supabase Storage", file_name=file_name)
            return url
            
        except Exception as e:
            logger.error(
                "Failed to upload image to Supabase",
                error=str(e),
                file_name=file_name
            )
            return None
    
    async def delete_image(
        self,
        file_name: str,
        bucket: str = "temp-images"
    ) -> bool:
        """
        Delete image from Supabase Storage.
        
        Args:
            file_name: Name of the file to delete
            bucket: Storage bucket name
            
        Returns:
            Success status
        """
        try:
            self.client.storage.from_(bucket).remove([file_name])
            logger.info("Image deleted from Supabase Storage", file_name=file_name)
            return True
            
        except Exception as e:
            logger.error(
                "Failed to delete image from Supabase",
                error=str(e),
                file_name=file_name
            )
            return False
    
    async def call_function(
        self,
        function_name: str,
        params: Dict[str, Any]
    ) -> Optional[Any]:
        """
        Call a Supabase database function.
        
        Args:
            function_name: Name of the function to call
            params: Parameters to pass to the function
            
        Returns:
            Function result or None if failed
        """
        try:
            response = self.client.rpc(function_name, params).execute()
            return response.data
            
        except Exception as e:
            logger.error(
                "Failed to call Supabase function",
                error=str(e),
                function=function_name
            )
            return None
    
    def subscribe_to_table(
        self,
        table: str,
        callback,
        filter_params: Optional[Dict] = None
    ):
        """
        Subscribe to real-time changes on a table.
        
        Args:
            table: Table name to subscribe to
            callback: Callback function for changes
            filter_params: Optional filters for subscription
        """
        try:
            channel = self.client.channel(f"public:{table}")
            
            if filter_params:
                channel = channel.on(
                    "postgres_changes",
                    {
                        "event": "*",
                        "schema": "public",
                        "table": table,
                        "filter": filter_params
                    },
                    callback
                )
            else:
                channel = channel.on(
                    "postgres_changes",
                    {
                        "event": "*",
                        "schema": "public",
                        "table": table
                    },
                    callback
                )
            
            channel.subscribe()
            logger.info(
                "Subscribed to real-time changes",
                table=table,
                filters=filter_params
            )
            
        except Exception as e:
            logger.error(
                "Failed to subscribe to table",
                error=str(e),
                table=table
            )


# Create singleton instance with fallback
try:
    if SUPABASE_AVAILABLE:
        supabase_client = SupabaseClient()
        logger.info("Supabase client initialized successfully")
    else:
        raise ImportError("Supabase not available")
except Exception as e:
    logger.warning(
        "Supabase initialization failed, falling back to memory client",
        error=str(e)
    )
    # Import and use memory client as fallback
    try:
        from bot.database.memory_client import memory_client
        supabase_client = memory_client
        logger.info("Fallback to memory client successful")
    except ImportError:
        logger.error("Memory client fallback also failed - creating minimal mock")
        # Create a minimal mock client for testing
        class MockClient:
            async def upsert_user(self, data): return None
            async def get_user(self, id): return None
            async def save_analysis(self, data): return None
            async def get_user_analyses(self, id, limit=10): return []
            async def check_rate_limit(self, id, type="daily"): return True, 999
            async def record_rate_limit(self, id, type="daily"): return True
            async def update_user_language(self, id, lang): return True
            async def delete_user_data(self, id): return True
            async def upload_image(self, bytes, name, bucket="temp"): return None
            async def delete_image(self, name, bucket="temp"): return True
            async def call_function(self, name, params): return None
        supabase_client = MockClient()
        logger.info("Mock client created")