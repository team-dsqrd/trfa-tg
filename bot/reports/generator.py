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

        # Emoji mapping for sections (Russian)
        self.section_emojis = {
            "структур": "🏗️",  # Структура лица
            "глаз": "👁️",      # Глаза
            "бров": "👁️",      # Брови
            "нос": "👃",        # Нос
            "губ": "👄",        # Губы
            "лоб": "🧠",        # Лоб
            "выражен": "😐",    # Выражение
            "психолог": "💭",   # Психологические
            "поведен": "🎭",    # Поведенческие
            "риск": "⚠️",       # Риски
            "совет": "💡",      # Советы
            "предостереж": "⚠️", # Предостережения
            "осторожн": "⚠️",   # Осторожность
            "внимани": "🔍",    # Внимание
        }

        # Risk level indicators
        self.risk_indicators = {
            "HIGH": "🔴",
            "MEDIUM": "🟡",
            "LOW": "🟢",
            "UNKNOWN": "⚪"
        }

    async def format_telegram_message(
        self,
        raw_analysis: str,
        structured_data: Dict,
        analysis_id: Optional[str] = None
    ) -> Dict:
        """
        Format the analysis into a visually appealing Telegram message.

        Args:
            raw_analysis: Raw text from GPT analysis
            structured_data: Parsed structured data
            analysis_id: Optional analysis ID for sharing

        Returns:
            Dictionary with formatted text and keyboard
        """
        try:
            # Extract key information
            nickname = structured_data.get("nickname", "Анализируемый")
            risk_level = structured_data.get("risk_level", "MEDIUM")
            confidence = structured_data.get("confidence_score", 75)

            # Format the message with visual structure
            formatted_message = self._create_formatted_report(
                raw_analysis,
                nickname,
                risk_level,
                confidence
            )

            # Create action keyboard
            keyboard = self._create_enhanced_keyboard(risk_level, analysis_id)

            # Check message length and truncate if needed
            if len(formatted_message) > self.max_message_length - 100:
                formatted_message = self._truncate_smartly(formatted_message)

            return {
                "text": formatted_message,
                "keyboard": keyboard
            }

        except Exception as e:
            logger.error(f"Failed to format message: {e}")
            # Fallback to raw analysis with basic formatting
            return {
                "text": self._create_simple_format(raw_analysis, structured_data),
                "keyboard": self._create_enhanced_keyboard("MEDIUM", analysis_id)
            }

    def _create_formatted_report(
        self,
        raw_analysis: str,
        nickname: str,
        risk_level: str,
        confidence: int
    ) -> str:
        """Create a visually formatted report."""

        # Header with analysis complete notification
        message = "🔍 *АНАЛИЗ ЗАВЕРШЕН*\n"
        message += "━" * 25 + "\n\n"

        # Profile summary box
        risk_emoji = self.risk_indicators.get(risk_level, "⚪")
        message += f"👤 *Профиль:* \"{nickname}\"\n"
        message += f"📊 *Уровень риска:* {risk_emoji} {self._translate_risk_level(risk_level)}\n"
        message += f"🎯 *Точность:* {self._create_confidence_bar(confidence)} {confidence}%\n\n"
        message += "═" * 25 + "\n\n"

        # Parse and format sections
        sections = self._parse_sections(raw_analysis)

        for section_title, section_content in sections.items():
            # Find appropriate emoji for section
            section_emoji = self._get_section_emoji(section_title)

            # Format section header
            message += f"{section_emoji} *{section_title.upper()}*\n"

            # Format section content
            formatted_content = self._format_section_content(section_content)
            message += formatted_content + "\n\n"

        # Add safety reminder footer
        message += "═" * 25 + "\n\n"
        message += "💡 *Помните:* доверяйте своей интуиции\n"
        message += "📍 Встречайтесь в общественных местах\n"
        message += "🛡️ Используйте /safety для советов по безопасности"

        return message

    def _parse_sections(self, raw_analysis: str) -> Dict[str, str]:
        """Parse raw analysis into sections."""
        sections = {}
        current_section = None
        current_content = []

        lines = raw_analysis.split('\n')

        for line in lines:
            # Check if this is a section header (numbered or contains keywords)
            if self._is_section_header(line):
                # Save previous section if exists
                if current_section:
                    sections[current_section] = '\n'.join(current_content)

                # Start new section
                current_section = self._clean_section_header(line)
                current_content = []
            elif current_section:
                # Add content to current section
                if line.strip():
                    current_content.append(line.strip())

        # Save last section
        if current_section and current_content:
            sections[current_section] = '\n'.join(current_content)

        # If no sections found, create basic structure
        if not sections:
            sections = self._create_default_sections(raw_analysis)

        return sections

    def _is_section_header(self, line: str) -> bool:
        """Check if a line is a section header."""
        line_lower = line.lower()

        # Check for numbered sections
        if re.match(r'^\d+\.?\s+', line):
            return True

        # Check for key section words
        section_keywords = [
            'структур', 'глаз', 'бров', 'нос', 'губ', 'лоб',
            'выражен', 'психолог', 'поведен', 'риск',
            'совет', 'предостереж', 'осторожн', 'рекоменд'
        ]

        return any(keyword in line_lower for keyword in section_keywords)

    def _clean_section_header(self, header: str) -> str:
        """Clean and format section header."""
        # Remove numbering
        header = re.sub(r'^\d+\.?\s*', '', header)
        # Remove markdown symbols
        header = header.replace('*', '').replace('#', '').replace(':', '')
        # Remove extra whitespace
        header = ' '.join(header.split())
        # Limit length
        if len(header) > 50:
            header = header[:47] + "..."
        return header

    def _get_section_emoji(self, section_title: str) -> str:
        """Get appropriate emoji for section title."""
        title_lower = section_title.lower()

        for keyword, emoji in self.section_emojis.items():
            if keyword in title_lower:
                return emoji

        # Default emoji for unknown sections
        return "📌"

    def _format_section_content(self, content: str) -> str:
        """Format section content with proper structure."""
        lines = content.split('\n')
        formatted_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if it's a bullet point
            if line.startswith(('•', '-', '*', '·')):
                # Ensure consistent bullet format
                line = '• ' + line.lstrip('•-*· ')
            elif not line.startswith('• '):
                # Add bullet if it's not already there
                line = '• ' + line

            # Limit line length for readability
            if len(line) > 100:
                # Smart wrap at word boundaries
                wrapped = self._wrap_line(line, 100)
                formatted_lines.extend(wrapped)
            else:
                formatted_lines.append(line)

        return '\n'.join(formatted_lines[:10])  # Limit to 10 lines per section

    def _wrap_line(self, line: str, max_length: int) -> list:
        """Wrap a long line at word boundaries."""
        if len(line) <= max_length:
            return [line]

        words = line.split()
        wrapped = []
        current = []
        current_length = 0

        for word in words:
            if current_length + len(word) + 1 <= max_length:
                current.append(word)
                current_length += len(word) + 1
            else:
                if current:
                    wrapped.append(' '.join(current))
                current = [word] if word.startswith('•') else ['  ' + word]
                current_length = len(current[0])

        if current:
            wrapped.append(' '.join(current))

        return wrapped

    def _create_default_sections(self, raw_analysis: str) -> Dict[str, str]:
        """Create default sections if parsing fails."""
        lines = raw_analysis.split('\n')

        # Try to extract key information
        sections = {}

        # Group lines into rough sections
        chunk_size = len(lines) // 4 if len(lines) > 4 else 1

        if chunk_size > 0:
            sections["Основные характеристики"] = '\n'.join(lines[:chunk_size])
            sections["Психологические маркеры"] = '\n'.join(lines[chunk_size:chunk_size*2])
            sections["Поведенческие паттерны"] = '\n'.join(lines[chunk_size*2:chunk_size*3])
            sections["Рекомендации"] = '\n'.join(lines[chunk_size*3:])
        else:
            sections["Анализ"] = raw_analysis

        return sections

    def _translate_risk_level(self, risk_level: str) -> str:
        """Translate risk level to Russian."""
        translations = {
            "HIGH": "ВЫСОКИЙ",
            "MEDIUM": "СРЕДНИЙ",
            "LOW": "НИЗКИЙ",
            "UNKNOWN": "НЕОПРЕДЕЛЕН"
        }
        return translations.get(risk_level, risk_level)

    def _create_confidence_bar(self, confidence: int) -> str:
        """Create a visual confidence bar."""
        filled = int(confidence / 10)
        empty = 10 - filled
        return "█" * filled + "░" * empty

    def _create_simple_format(self, raw_analysis: str, structured_data: Dict) -> str:
        """Create a simple formatted version as fallback."""
        nickname = structured_data.get("nickname", "Анализируемый")
        risk_level = structured_data.get("risk_level", "MEDIUM")
        confidence = structured_data.get("confidence_score", 75)
        risk_emoji = self.risk_indicators.get(risk_level, "⚪")

        message = f"""🔍 *Анализ завершен*

👤 *Субъект:* "{nickname}"
📊 *Уровень риска:* {risk_emoji} {self._translate_risk_level(risk_level)}
🎯 *Точность:* {confidence}%

━━━━━━━━━━━━━━━━━━━━━━━━━

{raw_analysis[:3500]}

━━━━━━━━━━━━━━━━━━━━━━━━━

💡 *Помните:* Это один из инструментов безопасности. Всегда доверяйте своей интуиции."""

        return message

    def _truncate_smartly(self, text: str) -> str:
        """Intelligently truncate text to fit Telegram's limits."""
        max_length = self.max_message_length - 300  # Leave room for footer

        if len(text) <= max_length:
            return text

        # Find the last complete section that fits
        sections = text.split('\n\n')
        truncated = ""

        for section in sections:
            if len(truncated) + len(section) + 100 < max_length:
                truncated += section + "\n\n"
            else:
                break

        # Always try to include safety reminder
        if "💡 *Помните:*" not in truncated:
            truncated += "\n\n💡 *Помните:* доверяйте своей интуиции"

        return truncated.strip()

    def _create_enhanced_keyboard(
        self,
        risk_level: str,
        analysis_id: Optional[str] = None
    ) -> Optional[InlineKeyboardMarkup]:
        """Create an enhanced inline keyboard with visual indicators."""
        keyboard_buttons = []

        # Share button if analysis_id provided
        if analysis_id:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    "📤 Поделиться анализом",
                    callback_data=f"share:{analysis_id}"
                )
            ])

        # Safety tips for medium/high risk
        if risk_level in ["MEDIUM", "HIGH"]:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    "🛡️ Советы по безопасности",
                    callback_data="show_safety"
                )
            ])

        # New analysis button
        keyboard_buttons.append([
            InlineKeyboardButton(
                "📸 Новый анализ",
                callback_data="prompt_photo"
            )
        ])

        # Premium features button
        keyboard_buttons.append([
            InlineKeyboardButton(
                "💎 Больше возможностей",
                callback_data="show_premium"
            )
        ])

        return InlineKeyboardMarkup(keyboard_buttons) if keyboard_buttons else None

    def _extract_key_points(self, text: str) -> str:
        """Extract key points from the analysis text."""
        key_points = []

        # Look for key phrases in Russian
        key_phrases = [
            "Будьте осторожны",
            "Обратите внимание",
            "Остерегайтесь",
            "Может проявлять",
            "Склонен к",
            "Характерно",
            "Важно помнить"
        ]

        lines = text.split('\n')
        for line in lines:
            for phrase in key_phrases:
                if phrase in line:
                    # Extract the relevant part
                    key_points.append('• ' + line.strip())
                    break

            if len(key_points) >= 5:
                break

        if key_points:
            return "*Ключевые моменты:*\n" + '\n'.join(key_points)

        return ""


# Create singleton instance
report_generator = ReportGenerator()