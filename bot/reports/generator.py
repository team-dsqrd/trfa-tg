"""
Report generator for formatting analysis results for Telegram.
"""

from typing import Dict, Optional
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import structlog
import re


logger = structlog.get_logger()


class ReportGenerator:
    """Generates formatted reports from analysis results."""
    
    def __init__(self):
        """Initialize the report generator."""
        self.max_message_length = 4096  # Telegram's max message length
        
    async def format_telegram_message(
        self,
        raw_analysis: str,
        structured_data: Dict
    ) -> Dict:
        """
        Format analysis results into a Telegram message.
        Now handles dating safety advice format.

        Args:
            raw_analysis: Raw text from GPT analysis
            structured_data: Parsed structured data

        Returns:
            Dictionary with formatted text and optional keyboard
        """
        try:
            # Check if this is a safety response or new format
            if structured_data.get("is_safety_response") or structured_data.get("advice_type") == "dating_safety":
                return self._format_safety_advice(raw_analysis, structured_data)

            # For legacy format (if any)
            formatted_text = self._clean_analysis_text(raw_analysis)

            # Ensure it fits within Telegram's limit
            if len(formatted_text) > self.max_message_length - 200:
                formatted_text = self._truncate_smartly(formatted_text)

            # Create inline keyboard for actions
            keyboard = self._create_safety_keyboard()

            return {
                "text": formatted_text,
                "keyboard": keyboard
            }

        except Exception as e:
            logger.error(
                "Failed to format report",
                error=str(e),
                exc_info=e
            )

            # Fallback formatting
            return {
                "text": self._create_fallback_report(raw_analysis, structured_data),
                "keyboard": None
            }

    def _format_safety_advice(self, raw_analysis: str, structured_data: Dict) -> Dict:
        """
        Format dating safety advice into a Telegram message.

        Args:
            raw_analysis: Raw text from GPT
            structured_data: Parsed data

        Returns:
            Formatted message dictionary
        """
        # Start with header
        message = "💝 **Dating Safety Advisor**\n"
        message += "=" * 25 + "\n\n"

        # Add main content
        if structured_data.get("safety_tips"):
            message += "🛡️ **Key Safety Tips:**\n"
            for i, tip in enumerate(structured_data["safety_tips"][:5], 1):
                message += f"{i}. {tip}\n"
            message += "\n"

        # Add sections if available
        if "safety_insights" in structured_data.get("sections", {}):
            insights = structured_data["sections"]["safety_insights"]
            # Clean and truncate if needed
            insights = self._clean_analysis_text(insights)
            if len(insights) > 500:
                insights = insights[:497] + "..."
            message += insights + "\n\n"

        # Add general reminder
        message += "💡 **Remember:**\n"
        message += "• Trust your instincts\n"
        message += "• Meet in public places\n"
        message += "• Tell a friend your plans\n"
        message += "• Take your time getting to know someone\n\n"

        # Add footer
        message += "_Stay safe and enjoy dating! Use /safety for more tips._"

        # Create keyboard with safety actions
        keyboard = self._create_safety_keyboard()

        return {
            "text": message,
            "keyboard": keyboard
        }

    def _create_safety_keyboard(self) -> Optional[InlineKeyboardMarkup]:
        """
        Create inline keyboard with safety-focused actions.

        Returns:
            InlineKeyboardMarkup or None
        """
        buttons = []

        # Safety tips button
        buttons.append([
            InlineKeyboardButton("🛡️ More Safety Tips", callback_data="show_safety")
        ])

        # New analysis button
        buttons.append([
            InlineKeyboardButton("💬 Get More Advice", callback_data="prompt_photo")
        ])

        # Premium button for additional features
        buttons.append([
            InlineKeyboardButton("✨ Premium Features", callback_data="show_premium")
        ])

        return InlineKeyboardMarkup(buttons) if buttons else None
    
    def _clean_analysis_text(self, text: str) -> str:
        """
        Clean and format the analysis text for Telegram.
        
        Args:
            text: Raw analysis text
            
        Returns:
            Cleaned and formatted text
        """
        # Ensure proper markdown formatting
        text = text.replace("**", "*")  # Convert to Telegram's bold format
        text = text.replace("###", "")  # Remove markdown headers
        text = text.replace("##", "")
        
        # Fix bullet points
        text = text.replace("•", "•")
        text = text.replace("- ", "• ")
        
        # Ensure emojis are properly spaced
        text = re.sub(r'([🔴🟡🟢⚠️💡📊🎯])', r'\1 ', text)
        
        # Clean up excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Ensure keywords are properly formatted
        text = re.sub(
            r'Keywords?:\s*\[([^\]]+)\]',
            lambda m: f"*Keywords:* {m.group(1)}",
            text
        )
        
        return text.strip()
    
    def _truncate_smartly(self, text: str) -> str:
        """
        Intelligently truncate text to fit Telegram's limits.
        
        Args:
            text: Text to truncate
            
        Returns:
            Truncated text
        """
        max_length = self.max_message_length - 300  # Leave room for footer
        
        if len(text) <= max_length:
            return text
        
        # Try to truncate at a section boundary
        sections = text.split("\n\n")
        truncated = ""
        
        for section in sections:
            if len(truncated) + len(section) + 100 < max_length:
                truncated += section + "\n\n"
            else:
                # We've reached the limit
                if "Cautionary Advice" not in truncated:
                    # Try to include at least the cautionary advice
                    for s in reversed(sections):
                        if "Cautionary Advice" in s or "Be mindful" in s:
                            truncated += "\n\n" + s
                            break
                break
        
        # Add truncation notice
        truncated += "\n\n_[Full analysis truncated due to length]_"
        
        return truncated.strip()
    
    def _create_action_keyboard(self, risk_level: str) -> Optional[InlineKeyboardMarkup]:
        """
        Create inline keyboard based on risk level.
        
        Args:
            risk_level: The risk level of the analysis
            
        Returns:
            InlineKeyboardMarkup or None
        """
        buttons = []
        
        # Add safety tips button for medium/high risk
        if risk_level in ["MEDIUM", "HIGH"]:
            buttons.append([
                InlineKeyboardButton("🛡️ Safety Tips", callback_data="show_safety")
            ])
        
        # Add new analysis button
        buttons.append([
            InlineKeyboardButton("📸 New Analysis", callback_data="prompt_photo")
        ])
        
        # Add premium button
        buttons.append([
            InlineKeyboardButton("💎 Unlock More Features", callback_data="show_premium")
        ])
        
        return InlineKeyboardMarkup(buttons) if buttons else None
    
    def _create_fallback_report(
        self,
        raw_analysis: str,
        structured_data: Dict
    ) -> str:
        """
        Create a fallback report if normal formatting fails.
        
        Args:
            raw_analysis: Raw analysis text
            structured_data: Parsed data
            
        Returns:
            Fallback formatted text
        """
        nickname = structured_data.get("nickname", "Subject")
        risk_level = structured_data.get("risk_level", "MEDIUM")
        confidence = structured_data.get("confidence_score", 75)
        
        risk_emoji = {
            "HIGH": "🔴",
            "MEDIUM": "🟡",
            "LOW": "🟢"
        }.get(risk_level, "⚪")
        
        fallback = f"""
🎯 *Analysis Complete*

*Subject:* "{nickname}"
*Risk Level:* {risk_emoji} {risk_level}
*Confidence:* {confidence}%

{self._extract_key_points(raw_analysis)}

💡 *Remember:* This analysis is one tool in your safety toolkit. Always trust your instincts and meet in public places for first dates.

Use /safety for dating safety tips.
"""
        
        return fallback.strip()
    
    def _extract_key_points(self, text: str) -> str:
        """
        Extract key points from the analysis text.
        
        Args:
            text: Raw analysis text
            
        Returns:
            Key points summary
        """
        key_points = []
        
        # Try to extract cautionary advice
        if "Be mindful of" in text:
            match = re.search(r'Be mindful of[:\s]+([^•\n]+)', text)
            if match:
                key_points.append(f"• Be mindful of {match.group(1).strip()}")
        
        if "Watch for" in text:
            match = re.search(r'Watch for[:\s]+([^•\n]+)', text)
            if match:
                key_points.append(f"• Watch for {match.group(1).strip()}")
        
        if "likely adept" in text:
            match = re.search(r'likely adept[:\s]+([^•\n]+)', text)
            if match:
                key_points.append(f"• May be adept at {match.group(1).strip()}")
        
        if key_points:
            return "*Key Observations:*\n" + "\n".join(key_points)
        
        # Fallback: extract first few lines
        lines = text.split('\n')
        summary_lines = []
        for line in lines[:10]:
            line = line.strip()
            if line and not line.startswith('#') and len(line) > 20:
                summary_lines.append(line)
                if len(summary_lines) >= 3:
                    break
        
        if summary_lines:
            return "*Analysis Summary:*\n" + "\n".join(summary_lines[:3])
        
        return "*Analysis completed.* Please review the risk assessment above."


# Create singleton instance
report_generator = ReportGenerator()