# Supabase Setup Guide for TheRedFlagApp Bot

This guide will walk you through setting up Supabase as the backend for TheRedFlagApp Telegram bot.

## Prerequisites

- A Supabase account (free tier available at [supabase.com](https://supabase.com))
- TheRedFlagApp bot codebase
- Telegram Bot Token from @BotFather
- OpenAI API Key with GPT-4V access

## Step 1: Create a Supabase Project

1. **Sign up/Login** to [Supabase Dashboard](https://app.supabase.com)

2. **Create New Project**:
   - Click "New Project"
   - Choose your organization
   - Project name: `theredflagapp` (or your preference)
   - Database password: Generate a strong password (save this!)
   - Region: Choose closest to your users
   - Click "Create new project"

3. **Wait for project initialization** (usually 1-2 minutes)

## Step 2: Set Up Database Schema

### Option A: Using Supabase Dashboard (Recommended)

1. Navigate to **SQL Editor** in your project dashboard
2. Click "New Query"
3. Copy the entire contents of `supabase/migrations/001_initial_schema.sql`
4. Paste into the SQL editor
5. Click "Run" to execute the migration
6. Verify tables were created in the **Table Editor**

### Option B: Using Supabase CLI

```bash
# Install Supabase CLI
npm install -g supabase

# Login to Supabase
supabase login

# Link your project
supabase link --project-ref [YOUR-PROJECT-REF]

# Run migrations
supabase db push
```

## Step 3: Configure Storage Bucket

1. Go to **Storage** in Supabase dashboard
2. Click "Create Bucket"
3. Create a bucket named `temp-images`:
   - Name: `temp-images`
   - Public: Toggle ON (for temporary image URLs)
   - File size limit: 10MB
   - Allowed MIME types: `image/jpeg`, `image/jpg`, `image/png`

4. Set up auto-deletion policy:
   ```sql
   -- Run this in SQL Editor to auto-delete images after 24 hours
   CREATE OR REPLACE FUNCTION delete_old_images()
   RETURNS void AS $$
   BEGIN
     DELETE FROM storage.objects 
     WHERE bucket_id = 'temp-images' 
     AND created_at < NOW() - INTERVAL '24 hours';
   END;
   $$ LANGUAGE plpgsql;
   
   -- Schedule the cleanup (requires pg_cron extension)
   SELECT cron.schedule(
     'delete-old-images',
     '0 * * * *', -- Every hour
     'SELECT delete_old_images();'
   );
   ```

## Step 4: Set Up Row Level Security (RLS)

Run these SQL commands in the SQL Editor to configure security:

```sql
-- Allow public read for feature flags
CREATE POLICY "Feature flags are viewable by everyone" 
ON feature_flags FOR SELECT 
USING (true);

-- Restrict user data access (adjust based on your auth strategy)
CREATE POLICY "Users can view own data" 
ON users FOR SELECT 
USING (telegram_id = current_setting('app.current_telegram_id')::BIGINT);

CREATE POLICY "Users can update own data" 
ON users FOR UPDATE 
USING (telegram_id = current_setting('app.current_telegram_id')::BIGINT);

-- Similar policies for analyses, feedback, etc.
```

## Step 5: Get Your API Keys

1. Go to **Settings** → **API** in your Supabase project
2. Copy the following values:
   - **Project URL**: `https://[YOUR-PROJECT-REF].supabase.co`
   - **Anon/Public Key**: For client-side operations
   - **Service Role Key**: For server-side admin operations (keep secret!)

3. Get your database connection string:
   - Go to **Settings** → **Database**
   - Copy the **Connection string** (URI format)
   - It should look like: `postgresql://postgres:[YOUR-PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres`

## Step 6: Configure Environment Variables

Create or update your `.env` file:

```bash
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Supabase
SUPABASE_URL=https://[YOUR-PROJECT-REF].supabase.co
SUPABASE_KEY=your_anon_public_key
SUPABASE_SERVICE_KEY=your_service_role_key

# Database (Supabase PostgreSQL)
DATABASE_URL=postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres

# Redis (optional - for local caching)
REDIS_URL=redis://localhost:6379/0

# Other settings
SECRET_KEY=generate_a_random_secret_key
ENVIRONMENT=production
```

## Step 7: Enable Realtime (Optional)

For real-time features:

1. Go to **Database** → **Replication**
2. Enable replication for tables:
   - `analyses` - For live analysis updates
   - `users` - For subscription changes

3. In your code, use the Supabase client to subscribe:
```python
# Example subscription to analyses table
def on_analysis_change(payload):
    print(f"Analysis changed: {payload}")

supabase_client.client.channel('public:analyses').on(
    'postgres_changes',
    {'event': '*', 'schema': 'public', 'table': 'analyses'},
    on_analysis_change
).subscribe()
```

## Step 8: Set Up Database Functions

Create useful database functions in SQL Editor:

```sql
-- Function to get daily statistics
CREATE OR REPLACE FUNCTION get_daily_stats(p_date DATE DEFAULT CURRENT_DATE)
RETURNS TABLE (
    total_users INTEGER,
    new_users INTEGER,
    total_analyses INTEGER,
    premium_users INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(DISTINCT u.id)::INTEGER as total_users,
        COUNT(DISTINCT CASE 
            WHEN DATE(u.created_at) = p_date 
            THEN u.id 
        END)::INTEGER as new_users,
        COUNT(DISTINCT a.id)::INTEGER as total_analyses,
        COUNT(DISTINCT CASE 
            WHEN u.subscription_tier != 'free' 
            THEN u.id 
        END)::INTEGER as premium_users
    FROM users u
    LEFT JOIN analyses a ON u.id = a.user_id 
        AND DATE(a.created_at) = p_date;
END;
$$ LANGUAGE plpgsql;
```

## Step 9: Test Your Connection

Run this Python script to test your Supabase connection:

```python
from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

# Create client
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

# Test connection by checking feature flags
try:
    response = supabase.table('feature_flags').select("*").execute()
    print("✅ Successfully connected to Supabase!")
    print(f"Feature flags: {response.data}")
except Exception as e:
    print(f"❌ Connection failed: {e}")
```

## Step 10: Deploy Your Bot

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run the bot
python -m bot.main
```

### Docker Deployment
```bash
# Build and run
docker-compose up -d
```

### Production Deployment

For production, consider:

1. **Webhook Mode**: Set up a webhook URL instead of polling
2. **SSL Certificate**: Required for webhooks
3. **Monitoring**: Set up Sentry for error tracking
4. **Backup Strategy**: Enable Supabase automatic backups (Pro plan)
5. **Rate Limiting**: Configure based on your plan limits

## Monitoring & Maintenance

### Supabase Dashboard Monitoring

1. **Database**: Monitor table sizes and query performance
2. **Auth**: Track user signups and authentication
3. **Storage**: Monitor storage usage and file counts
4. **Realtime**: Check active subscriptions
5. **Logs**: Review edge function and database logs

### Useful SQL Queries

```sql
-- Check daily usage
SELECT * FROM get_daily_stats();

-- Most active users
SELECT u.username, COUNT(a.id) as analysis_count
FROM users u
JOIN analyses a ON u.id = a.user_id
GROUP BY u.id, u.username
ORDER BY analysis_count DESC
LIMIT 10;

-- Risk level distribution
SELECT risk_level, COUNT(*) as count
FROM analyses
GROUP BY risk_level;
```

## Troubleshooting

### Common Issues

1. **Connection Refused**
   - Check your DATABASE_URL format
   - Ensure your IP is not blocked
   - Verify project is active

2. **Permission Denied**
   - Check RLS policies
   - Use service role key for admin operations
   - Verify table permissions

3. **Rate Limiting**
   - Free tier: 500 requests per hour
   - Implement caching with Redis
   - Upgrade plan if needed

### Getting Help

- [Supabase Documentation](https://supabase.com/docs)
- [Supabase Discord](https://discord.supabase.com)
- [GitHub Issues](https://github.com/supabase/supabase/issues)

## Security Best Practices

1. **Never expose service role key** in client-side code
2. **Use environment variables** for all secrets
3. **Enable RLS** on all tables
4. **Regularly rotate** API keys
5. **Monitor** for unusual activity
6. **Backup** your data regularly

## Cost Optimization

### Free Tier Limits (as of 2024)
- 500MB database
- 1GB storage
- 2GB bandwidth
- 50,000 requests/month

### Tips to Stay Within Limits
1. Use Redis for caching frequent queries
2. Compress images before storage
3. Clean up old data regularly
4. Use database functions instead of multiple queries
5. Enable connection pooling

## Next Steps

1. ✅ Test bot with a few users
2. ✅ Monitor performance and costs
3. ✅ Set up automated backups
4. ✅ Implement analytics dashboard
5. ✅ Scale based on usage patterns