"""
Report generator for formatting analysis results for Telegram with comprehensive native formatting.
"""

from typing import Dict, Optional, List
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import structlog
import re


logger = structlog.get_logger()


class TelegramNativeFormatter:
    """Advanced Telegram native formatting without markdown dependencies."""

    @staticmethod
    def convert_markdown_to_native(text: str) -> str:
        """
        Convert markdown patterns to Telegram-native alternatives.

        Args:
            text: Text potentially containing markdown

        Returns:
            Text with native Telegram formatting
        """
        # Replace bold markdown **text** with Unicode emphasis
        text = re.sub(r'\*\*(.*?)\*\*', r'⚡ \1 ⚡', text)

        # Replace italic markdown *text* with Unicode emphasis
        text = re.sub(r'\*(.*?)\*', r'✨ \1 ✨', text)

        # Replace inline code `text` with monospace alternatives
        text = re.sub(r'`(.*?)`', r'｢\1｣', text)

        # Replace underlined text __text__ with special emphasis
        text = re.sub(r'__(.*?)__', r'🔸 \1 🔸', text)

        # Replace strikethrough ~~text~~ with crossed out alternatives
        text = re.sub(r'~~(.*?)~~', r'❌ \1', text)

        return text

    @staticmethod
    def create_header(text: str, level: int = 1) -> str:
        """Create header without markdown."""
        if level == 1:
            return f"════ {text.upper()} ════"
        elif level == 2:
            return f"━━━ {text.upper()} ━━━"
        elif level == 3:
            return f"▫️ {text.upper()}"
        else:
            return f"🔸 {text}"

    @staticmethod
    def create_bold(text: str) -> str:
        """Create bold-like emphasis without markdown."""
        return f"⚡ {text.upper()} ⚡"

    @staticmethod
    def create_emphasis(text: str) -> str:
        """Create emphasis without italics."""
        return f"✨ {text} ✨"

    @staticmethod
    def create_monospace(text: str) -> str:
        """Create monospace-like text without backticks."""
        return f"｢{text}｣"

    @staticmethod
    def create_success_box(text: str) -> str:
        """Create success message box."""
        return f"✅ ▌{text}"

    @staticmethod
    def create_warning_box(text: str) -> str:
        """Create warning message box."""
        return f"⚠️ ▌{text}"

    @staticmethod
    def create_error_box(text: str) -> str:
        """Create error message box."""
        return f"❌ ▌{text}"

    @staticmethod
    def create_info_box(text: str) -> str:
        """Create info message box."""
        return f"💡 ▌{text}"


class ReportGenerator:
    """Generates formatted reports from analysis results."""

    def __init__(self):
        """Initialize the report generator."""
        self.max_message_length = 4096  # Telegram's max message length

        # Enhanced emoji mapping for sections (Russian)
        self.section_emojis = {
            # Facial structure
            "структур": "🏗️",  # Структура лица
            "лиц": "👤",        # Лицо
            "черт": "✨",        # Черты
            "форм": "🔷",       # Форма

            # Features
            "глаз": "👁️",      # Глаза
            "бров": "👁️",      # Брови
            "нос": "👃",        # Нос
            "губ": "👄",        # Губы
            "рот": "👄",        # Рот
            "лоб": "🧠",        # Лоб
            "подбород": "📐",   # Подбородок
            "скул": "💎",       # Скулы

            # Expressions
            "выражен": "😐",    # Выражение
            "мимик": "🎭",      # Мимика
            "взгляд": "👀",     # Взгляд
            "улыбк": "😊",      # Улыбка

            # Psychological aspects
            "психолог": "💭",   # Психологические
            "характер": "🧬",   # Характер
            "личност": "🎯",    # Личность
            "темперамент": "⚡", # Темперамент
            "эмоци": "💫",      # Эмоции

            # Behavioral patterns
            "поведен": "🎭",    # Поведенческие
            "манипул": "🕸️",    # Манипуляции
            "контрол": "🎛️",    # Контроль
            "агресс": "🔥",     # Агрессия
            "доминир": "👑",    # Доминирование

            # Risk assessment
            "риск": "⚠️",       # Риски
            "опасн": "🚨",      # Опасность
            "угроз": "⛔",      # Угрозы
            "предостереж": "⚠️", # Предостережения
            "осторожн": "⚠️",   # Осторожность
            "внимани": "🔍",    # Внимание
            "тревог": "📢",     # Тревоги

            # Advice and recommendations
            "совет": "💡",      # Советы
            "рекоменд": "📋",   # Рекомендации
            "предложен": "✅",  # Предложения
            "вывод": "🎯",      # Выводы
            "заключен": "📝",   # Заключение

            # Relationship aspects
            "отношен": "💕",    # Отношения
            "партнер": "👫",    # Партнер
            "близост": "💞",    # Близость
            "довер": "🤝",      # Доверие
            "совместим": "⚖️",  # Совместимость

            # Safety and security
            "безопасн": "🛡️",  # Безопасность
            "защит": "🛡️",     # Защита
            "предосторож": "⚠️", # Предосторожности
        }

        # Contextual emoji sets for different content types
        self.contextual_emojis = {
            "positive_traits": ["✨", "🌟", "⭐", "💫", "🌸", "🎊", "🎉", "💎"],
            "negative_traits": ["⚠️", "🚨", "⛔", "🔥", "💥", "⚡", "🌪️", "❌"],
            "neutral_traits": ["📊", "📈", "📉", "📋", "📌", "🔍", "🔎", "📝"],
            "behavioral": ["🎭", "🎪", "🎨", "🎯", "🎲", "🎳", "🎮", "🎵"],
            "psychological": ["💭", "🧠", "🧬", "⚙️", "🔬", "🔭", "💡", "🎯"],
            "risk_indicators": ["🚨", "⚠️", "⛔", "🔴", "📢", "🚩", "⚡", "💥"],
            "safety_advice": ["🛡️", "🔒", "🗝️", "🔐", "💪", "🤝", "👥", "🏠"],
            "relationship": ["💕", "💞", "💖", "👫", "🤝", "💑", "👥", "⚖️"]
        }

        # Risk level visual indicators with enhanced presentation
        self.risk_visual = {
            "HIGH": {"emoji": "🔴", "bar": "██████████", "text": "КРИТИЧЕСКИЙ", "icon": "🚨"},
            "MEDIUM": {"emoji": "🟡", "bar": "██████░░░░", "text": "УМЕРЕННЫЙ", "icon": "⚠️"},
            "LOW": {"emoji": "🟢", "bar": "███░░░░░░░", "text": "НИЗКИЙ", "icon": "✅"},
            "UNKNOWN": {"emoji": "⚪", "bar": "░░░░░░░░░░", "text": "НЕОПРЕДЕЛЕН", "icon": "❓"}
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
            formatter = TelegramNativeFormatter()
            # Clean raw analysis from any markdown dependencies
            clean_analysis = formatter.convert_markdown_to_native(raw_analysis)

            # Extract key information
            nickname = structured_data.get("nickname", "Анализируемый")
            risk_level = structured_data.get("risk_level", "MEDIUM")
            confidence = structured_data.get("confidence_score", 75)

            # Format the message with visual structure
            formatted_message = self._create_formatted_report(
                clean_analysis,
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

    async def format_telegram_messages(
        self,
        raw_analysis: str,
        structured_data: Dict,
        analysis_id: Optional[str] = None
    ) -> list:
        """
        Format the analysis into multiple Telegram messages to avoid text cutoff.

        Args:
            raw_analysis: Raw text from GPT analysis
            structured_data: Parsed structured data
            analysis_id: Optional analysis ID for sharing

        Returns:
            List of dictionaries with formatted text and optional keyboard
        """
        try:
            messages = []
            formatter = TelegramNativeFormatter()

            # Clean raw analysis from any markdown dependencies
            clean_analysis = formatter.convert_markdown_to_native(raw_analysis)

            # Extract key information
            nickname = structured_data.get("nickname", "Анализируемый")
            risk_level = structured_data.get("risk_level", "MEDIUM")
            confidence = structured_data.get("confidence_score", 75)
            risk_visual = self.risk_visual.get(risk_level, self.risk_visual["UNKNOWN"])

            # Parse sections first using clean analysis
            sections = self._parse_sections(clean_analysis)
            total_sections = len(sections)

            # Message 1: Header with enhanced profile summary
            header_msg = f"🔍 {self._to_telegram_native('АНАЛИЗ ЗАВЕРШЕН', 'header')} 🔍\n\n"
            header_msg += f"{self._create_visual_separator('double')}\n\n"

            # Profile info with enhanced visuals
            header_msg += f"👤 {self._to_telegram_native('ПРОФИЛЬ', 'section')}\n"
            header_msg += f"📛 ｢{nickname}｣\n\n"

            # Risk assessment with visual bar
            header_msg += f"📊 {self._to_telegram_native('УРОВЕНЬ РИСКА', 'section')}\n"
            header_msg += f"{risk_visual['icon']} {risk_visual['emoji']} {risk_visual['bar']}\n"
            header_msg += f"🎯 {self._to_telegram_native(risk_visual['text'], 'highlight')}\n\n"

            # Confidence with enhanced visual
            header_msg += f"📈 {self._to_telegram_native('ТОЧНОСТЬ АНАЛИЗА', 'section')}\n"
            header_msg += f"{self._create_confidence_visual(confidence)}\n\n"

            header_msg += f"{self._create_visual_separator('wave')}\n\n"
            header_msg += f"📋 ✨ Анализ включает {total_sections} разделов\n"
            header_msg += f"⬇️ 👀 {self._to_telegram_native('ЧИТАЙТЕ НИЖЕ', 'emphasis')}"

            messages.append({
                "text": header_msg,
                "type": "header"
            })

            # Messages 2-N: Each section as separate message
            section_num = 0
            for section_title, section_content in sections.items():
                section_num += 1

                # Find appropriate emoji for section
                section_emoji = self._get_section_emoji(section_title)

                # Create enhanced section message with progress indicator
                progress_emoji = "🔸" if section_num <= total_sections // 2 else "🔹"
                section_msg = f"📄 {progress_emoji} ｢{section_num}/{total_sections}｣ {section_emoji}\n"
                section_msg += f"{self._to_telegram_native(section_title, 'section')}\n\n"
                section_msg += f"{self._create_visual_separator('dotted')}\n\n"

                # Format section content
                formatted_content = self._format_section_content(section_content)

                # If content is too long, split it
                if len(section_msg + formatted_content) > 3500:
                    # Split content into chunks
                    content_lines = formatted_content.split('\n')
                    current_chunk = section_msg
                    chunk_num = 1

                    for line in content_lines:
                        if len(current_chunk + line + '\n') < 3500:
                            current_chunk += line + '\n'
                        else:
                            # Save current chunk with enhanced formatting
                            if chunk_num > 1:
                                chunk_header = f"📄 {progress_emoji} ｢{section_num}/{total_sections}｣ {section_emoji}\n"
                                chunk_header += f"{self._to_telegram_native(f'{section_title} (часть {chunk_num})', 'section')}\n\n"
                                chunk_header += f"{self._create_visual_separator('dotted')}\n\n"
                                current_chunk = chunk_header + current_chunk
                            messages.append({
                                "text": current_chunk.strip(),
                                "type": "section"
                            })
                            # Start new chunk
                            chunk_num += 1
                            current_chunk = line + '\n'

                    # Add remaining chunk
                    if current_chunk.strip():
                        if chunk_num > 1:
                            chunk_header = f"📄 {progress_emoji} ｢{section_num}/{total_sections}｣ {section_emoji}\n"
                            chunk_header += f"{self._to_telegram_native(f'{section_title} (часть {chunk_num})', 'section')}\n\n"
                            chunk_header += f"{self._create_visual_separator('dotted')}\n\n"
                            current_chunk = chunk_header + current_chunk
                        messages.append({
                            "text": current_chunk.strip(),
                            "type": "section"
                        })
                else:
                    section_msg += formatted_content
                    messages.append({
                        "text": section_msg,
                        "type": "section"
                    })

            # Final message: Enhanced safety reminder with action buttons
            footer_msg = f"{self._create_visual_separator('double')}\n\n"
            footer_msg += f"✅ {self._to_telegram_native('АНАЛИЗ ЗАВЕРШЕН', 'header')} ✅\n\n"

            # Safety tips with enhanced formatting
            footer_msg += f"🛡️ {self._to_telegram_native('ПРАВИЛА БЕЗОПАСНОСТИ', 'section')}\n\n"
            footer_msg += f"💡 🔸 Доверяйте своей интуиции\n"
            footer_msg += f"📍 🔸 Встречайтесь в общественных местах\n"
            footer_msg += f"🛡️ 🔸 Используйте /safety для советов\n\n"

            # Add enhanced risk-specific advice
            if risk_level == "HIGH":
                footer_msg += f"🚨 {self._to_telegram_native('КРИТИЧЕСКОЕ ПРЕДУПРЕЖДЕНИЕ', 'highlight')} 🚨\n"
                footer_msg += f"⛔ Обнаружен высокий уровень риска!\n"
                footer_msg += f"🔴 Будьте особенно осторожны с этим человеком\n\n"
            elif risk_level == "MEDIUM":
                footer_msg += f"⚠️ {self._to_telegram_native('ВНИМАНИЕ', 'highlight')} ⚠️\n"
                footer_msg += f"🟡 Обнаружены потенциальные риски\n"
                footer_msg += f"🔍 Рекомендуем дополнительную проверку\n\n"

            # Create action keyboard
            keyboard = self._create_enhanced_keyboard(risk_level, analysis_id)

            messages.append({
                "text": footer_msg,
                "type": "footer",
                "keyboard": keyboard
            })

            return messages

        except Exception as e:
            logger.error(f"Failed to format multiple messages: {e}")
            # Fallback to single message format
            single_msg = await self.format_telegram_message(
                raw_analysis,
                structured_data,
                analysis_id
            )
            return [single_msg]

    def _create_formatted_report(
        self,
        raw_analysis: str,
        nickname: str,
        risk_level: str,
        confidence: int
    ) -> str:
        """Create a visually formatted report."""

        # Enhanced header with analysis complete notification
        message = f"🔍 {self._to_telegram_native('АНАЛИЗ ЗАВЕРШЕН', 'header')} 🔍\n\n"
        message += f"{self._create_visual_separator('thick')}\n\n"

        # Enhanced profile summary
        risk_visual = self.risk_visual.get(risk_level, self.risk_visual["UNKNOWN"])
        message += f"👤 {self._to_telegram_native('ПРОФИЛЬ', 'section')}\n"
        message += f"📛 ｢{nickname}｣\n\n"
        message += f"📊 {self._to_telegram_native('УРОВЕНЬ РИСКА', 'section')}\n"
        message += f"{risk_visual['icon']} {risk_visual['emoji']} {risk_visual['bar']}\n"
        message += f"🎯 {self._to_telegram_native(risk_visual['text'], 'highlight')}\n\n"
        message += f"📈 {self._to_telegram_native('ТОЧНОСТЬ', 'section')}\n"
        message += f"{self._create_confidence_visual(confidence)}\n\n"
        message += f"{self._create_visual_separator('double')}\n\n"

        # Parse and format sections
        sections = self._parse_sections(raw_analysis)

        for section_title, section_content in sections.items():
            # Find appropriate emoji for section
            section_emoji = self._get_section_emoji(section_title)

            # Enhanced section header formatting
            message += f"{section_emoji} {self._to_telegram_native(section_title, 'section')}\n\n"

            # Enhanced section content formatting
            formatted_content = self._format_section_content(section_content)
            message += formatted_content + "\n\n"

        # Enhanced safety reminder footer
        message += f"{self._create_visual_separator('double')}\n\n"
        message += f"🛡️ {self._to_telegram_native('ПРАВИЛА БЕЗОПАСНОСТИ', 'section')}\n\n"
        message += f"💡 🔸 Доверяйте своей интуиции\n"
        message += f"📍 🔸 Встречайтесь в общественных местах\n"
        message += f"🛡️ 🔸 Используйте /safety для советов"

        return message

    def _parse_sections(self, raw_analysis: str) -> Dict[str, str]:
        """Parse raw analysis into sections preserving all original content."""

        # Log initial state
        logger.info(
            "Starting section parsing",
            raw_analysis_length=len(raw_analysis),
            raw_preview=raw_analysis[:100] + "..." if len(raw_analysis) > 100 else raw_analysis
        )

        sections = {}
        current_section = None
        current_content = []

        lines = raw_analysis.split('\n')

        # Parse sections - preserve ALL detected sections
        for line in lines:
            # Check if this is a section header
            if self._is_section_header(line):
                # Save previous section if exists (even if minimal content)
                if current_section:
                    content = '\n'.join(current_content)
                    # Only skip completely empty sections (no content at all)
                    if content.strip():
                        sections[current_section] = content
                    else:
                        # Even empty sections get preserved with a minimal placeholder
                        sections[current_section] = ""

                # Start new section
                current_section = self._clean_section_header(line)
                current_content = []
            elif current_section:
                # Add ALL content to current section (preserve everything)
                current_content.append(line.rstrip())

        # Save last section if it exists
        if current_section:
            content = '\n'.join(current_content)
            sections[current_section] = content

        # Log parsed sections
        self._log_section_parsing_debug(raw_analysis, sections, "parsed_sections")

        # Only use fallback if NO sections detected at all
        if not sections:
            logger.warning("No sections detected in initial parsing, using smart fallback")
            sections = self._create_smart_fallback_sections(raw_analysis)
        else:
            logger.info(f"Preserved all {len(sections)} detected sections without filtering")

        # Log final result
        self._log_section_parsing_debug(raw_analysis, sections, "final_result")

        logger.info(
            "Section parsing completed successfully",
            final_section_count=len(sections),
            section_titles=list(sections.keys())
        )

        return sections

    def _is_section_header(self, line: str) -> bool:
        """Check if a line is a section header with strict validation."""
        line_stripped = line.strip()
        line_lower = line_stripped.lower()

        # Must be substantial length for a header (not too short, not too long)
        if len(line_stripped) < 10 or len(line_stripped) > 120:
            return False

        # Numbered sections: require proper format (1-2 digits + period + space + substantial text)
        numbered_match = re.match(r'^(\d{1,2})\.\s+(.{10,})', line_stripped)
        if numbered_match:
            header_text = numbered_match.group(2).strip()
            # Ensure it looks like a section title, not regular text
            if any(word in header_text.lower() for word in ['структур', 'глаз', 'нос', 'губ', 'лоб', 'выражен', 'риск', 'совет']):
                return True
            # Check if it's a short, title-like phrase (not a full sentence)
            return len(header_text.split()) <= 8 and not header_text.endswith('.')

        # Keyword sections: require keyword at START of line + proper title format
        # Updated to match actual Russian prompt structure from bot_RU.md
        section_keywords = [
            # Exact new Russian prompt sections (bot_RU.md structure) - markdown format
            '**краткий физиогномический комментарий:**',
            '**потенциальные риски и опасные наклонности:**',
            '**тайные мотивы и скрытые черты:**',
            '**на что стоит обратить внимание при взаимодействии:**',

            # Same sections without markdown formatting (fallback)
            'краткий физиогномический комментарий:',
            'потенциальные риски и опасные наклонности:',
            'тайные мотивы и скрытые черты:',
            'на что стоит обратить внимание при взаимодействии:',

            # Partial keyword matching for robustness
            'краткий физиогномический', 'физиогномический комментарий',
            'потенциальные риски', 'риски и опасные', 'опасные наклонности',
            'тайные мотивы', 'мотивы и скрытые', 'скрытые черты',
            'на что стоит обратить внимание', 'обратить внимание при взаимодействии',
            'что стоит обратить внимание', 'внимание при взаимодействии',

            # Ukrainian equivalent sections
            'короткий фізіогномічний', 'потенційні ризики', 'таємні мотиви',
            'на що варто звернути увагу',

            # Legacy keywords (for backward compatibility)
            'структура лица', 'анализ лица', 'черты лица',
            'глаза и брови', 'область глаз', 'выражение глаз',
            'нос и губы', 'форма носа', 'губы и рот',
            'общее выражение', 'выражение лица', 'мимика',
            'психологические', 'психологический', 'поведенческие',
            'риски и', 'предостережения',
            'советы и', 'рекомендации', 'заключение'
        ]

        # Check for keyword matches with debug logging
        matched_keywords = []
        for keyword in section_keywords:
            if line_lower.startswith(keyword):
                matched_keywords.append(keyword)
                remaining_text = line_stripped[len(keyword):].strip()
                # Should have some additional text but not be too long (title-like)
                if 5 <= len(remaining_text) <= 50:
                    logger.info(
                        "Section header detected (with text)",
                        line=line_stripped[:100],
                        keyword=keyword,
                        remaining_text=remaining_text
                    )
                    return True
                # Or be exactly the keyword (standalone section title)
                elif len(remaining_text) == 0:
                    logger.info(
                        "Section header detected (standalone)",
                        line=line_stripped[:100],
                        keyword=keyword
                    )
                    return True

        # Log failed detection attempts for lines that might look like headers
        if len(line_stripped) > 10 and len(line_stripped) < 100:
            logger.debug(
                "Section header detection failed",
                line=line_stripped[:100],
                line_length=len(line_stripped),
                matched_keywords=matched_keywords if matched_keywords else "none"
            )

        return False

    def _validate_section_content(self, content: str) -> bool:
        """Validate that section has meaningful content."""
        if not content or len(content.strip()) < 20:
            return False

        # Check for substantial words (not just bullet points and short words)
        words = content.strip().split()
        meaningful_words = [w for w in words if len(w) > 3 and not w.startswith('•') and not w.startswith('-')]

        # Must have at least 5 meaningful words
        if len(meaningful_words) < 5:
            return False

        # Check for variety in content (not just repeated phrases)
        unique_words = set(w.lower() for w in meaningful_words)
        if len(unique_words) < max(3, len(meaningful_words) * 0.4):
            return False

        return True

    def _filter_empty_sections(self, sections: Dict[str, str]) -> Dict[str, str]:
        """Remove empty or low-quality sections."""
        filtered = {}
        removed_sections = []

        for title, content in sections.items():
            if self._validate_section_content(content):
                filtered[title] = content
            else:
                removed_sections.append(title)
                logger.warning(
                    f"Filtered empty/low-quality section",
                    section_title=title,
                    content_length=len(content),
                    content_preview=content[:50] + "..." if len(content) > 50 else content
                )

        if removed_sections:
            logger.info(
                f"Section filtering completed",
                original_count=len(sections),
                filtered_count=len(filtered),
                removed_sections=removed_sections
            )

        return filtered

    def _apply_quality_control(self, sections: Dict[str, str], raw_analysis: str) -> Dict[str, str]:
        """Apply quality control and fallback if section parsing failed."""

        # If too many sections detected, likely parsing error
        if len(sections) > 12:
            logger.warning(
                f"Quality control: Too many sections detected ({len(sections)}), using fallback",
                section_titles=list(sections.keys())
            )
            return self._create_smart_fallback_sections(raw_analysis)

        # If too few sections, might be parsing failure
        if len(sections) < 2:
            logger.warning(
                f"Quality control: Too few sections detected ({len(sections)}), using fallback"
            )
            return self._create_smart_fallback_sections(raw_analysis)

        # Check if most sections are valid
        valid_sections = {title: content for title, content in sections.items()
                         if self._validate_section_content(content)}

        valid_ratio = len(valid_sections) / len(sections) if sections else 0

        if valid_ratio < 0.5:  # Less than 50% valid sections
            logger.warning(
                f"Quality control: Only {len(valid_sections)}/{len(sections)} sections valid ({valid_ratio:.1%}), using fallback"
            )
            return self._create_smart_fallback_sections(raw_analysis)

        logger.info(
            f"Quality control passed",
            total_sections=len(sections),
            valid_sections=len(valid_sections),
            valid_ratio=f"{valid_ratio:.1%}"
        )

        return valid_sections

    def _create_smart_fallback_sections(self, raw_analysis: str) -> Dict[str, str]:
        """Create intelligent fallback sections when parsing fails."""

        # Try to split by clear paragraph breaks first
        paragraphs = [p.strip() for p in raw_analysis.split('\n\n') if p.strip() and len(p.strip()) > 30]

        if len(paragraphs) >= 3:
            # Group paragraphs into logical sections
            mid_point = len(paragraphs) // 2

            sections = {
                "Основные характеристики": '\n\n'.join(paragraphs[:mid_point]),
                "Детальный анализ": '\n\n'.join(paragraphs[mid_point:-1]),
                "Выводы и рекомендации": paragraphs[-1]
            }

            # Validate each section
            validated_sections = {}
            for title, content in sections.items():
                if self._validate_section_content(content):
                    validated_sections[title] = content

            if len(validated_sections) >= 2:
                logger.info("Smart fallback: Created sections from paragraphs")
                return validated_sections

        # Final fallback: single comprehensive section
        if len(raw_analysis.strip()) > 100:
            logger.info("Smart fallback: Using single section")
            return {"Полный анализ": raw_analysis.strip()}

        # Emergency fallback for very short content
        logger.warning("Emergency fallback: Analysis too short for sectioning")
        return {"Анализ": raw_analysis.strip() if raw_analysis.strip() else "Анализ недоступен"}

    def _log_section_parsing_debug(self, raw_analysis: str, sections: Dict[str, str], stage: str):
        """Log detailed parsing information for debugging."""

        empty_sections = [title for title, content in sections.items() if len(content.strip()) < 20]

        logger.info(
            f"Section parsing debug ({stage})",
            raw_analysis_length=len(raw_analysis),
            sections_detected=len(sections),
            section_titles=list(sections.keys()),
            section_lengths={title: len(content) for title, content in sections.items()},
            empty_sections=empty_sections,
            empty_count=len(empty_sections)
        )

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
        """Get appropriate emoji for section title with enhanced context awareness."""
        title_lower = section_title.lower()

        # Enhanced section detection with priority order
        priority_mappings = [
            # High priority - specific risk/safety terms
            (["риск", "опасн", "угроз"], "🚨"),
            (["предостереж", "осторожн", "тревог"], "⚠️"),
            (["безопасн", "защит"], "🛡️"),

            # Medium priority - behavioral analysis
            (["поведен", "манипул", "агресс"], "🎭"),
            (["контрол", "доминир"], "👑"),
            (["психолог", "эмоци", "характер"], "💭"),

            # Lower priority - physical features
            (["глаз", "бров", "взгляд"], "👁️"),
            (["губ", "рот", "улыбк"], "👄"),
            (["нос"], "👃"),
            (["лоб"], "🧠"),

            # Advice and recommendations
            (["совет", "рекоменд"], "💡"),
            (["вывод", "заключен"], "🎯"),
        ]

        # Check priority mappings first
        for keywords, emoji in priority_mappings:
            if any(keyword in title_lower for keyword in keywords):
                return emoji

        # Fallback to original mappings
        for keyword, emoji in self.section_emojis.items():
            if keyword in title_lower:
                return emoji

        # Enhanced default based on content analysis
        if any(word in title_lower for word in ["анализ", "оценк", "исследован"]):
            return "🔍"
        elif any(word in title_lower for word in ["структур", "форм"]):
            return "🏗️"

        return "📌"

    def _enhance_section_presentation(self, section_title: str, section_content: str) -> Dict[str, str]:
        """Enhance section presentation with intelligent content categorization."""
        title_lower = section_title.lower()

        # Determine section type for enhanced formatting
        if any(keyword in title_lower for keyword in ["риск", "опасн", "угроз", "предостереж"]):
            card_type = "warning"
            enhanced_content = self._format_risk_content(section_content)
        elif any(keyword in title_lower for keyword in ["совет", "рекоменд", "предложен"]):
            card_type = "info"
            enhanced_content = self._format_advice_content(section_content)
        elif any(keyword in title_lower for keyword in ["поведен", "психолог", "характер"]):
            card_type = "behavior"
            enhanced_content = self._format_behavioral_content(section_content)
        elif any(keyword in title_lower for keyword in ["глаз", "нос", "губ", "лоб", "структур"]):
            card_type = "feature"
            enhanced_content = self._format_feature_content(section_content)
        else:
            card_type = "default"
            enhanced_content = self._format_section_content(section_content)

        return {
            "type": card_type,
            "content": enhanced_content,
            "emoji": self._get_section_emoji(section_title)
        }

    def _format_risk_content(self, content: str) -> str:
        """Format risk-related content with appropriate visual emphasis."""
        lines = content.split('\n')
        formatted = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Apply risk-specific formatting
            if any(word in line.lower() for word in ["высок", "критич", "серьезн"]):
                formatted.append(f"🔴 {self._create_visual_box(line, 'warning')}")
            elif any(word in line.lower() for word in ["средн", "умерен"]):
                formatted.append(f"🟡 {self._create_visual_box(line, 'info')}")
            elif any(word in line.lower() for word in ["низк", "минимальн"]):
                formatted.append(f"🟢 {self._create_visual_box(line, 'success')}")
            else:
                formatted.append(f"⚠️ {line}")

        return '\n'.join(formatted[:6])

    def _format_advice_content(self, content: str) -> str:
        """Format advice content with helpful visual cues."""
        lines = content.split('\n')
        formatted = []

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            # Clean bullet points and add advice emoji
            if line.startswith(('•', '-', '*')):
                clean_line = line.lstrip('•-* ')
                formatted.append(f"💡 {clean_line}")
            else:
                formatted.append(f"📋 {line}")

        return '\n'.join(formatted[:6])

    def _format_behavioral_content(self, content: str) -> str:
        """Format behavioral analysis content with psychological emphasis."""
        lines = content.split('\n')
        formatted = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Apply behavioral-specific formatting
            if any(word in line.lower() for word in ["агресс", "враждебн", "контрол"]):
                formatted.append(f"🔥 {line}")
            elif any(word in line.lower() for word in ["манипул", "обман", "скрыт"]):
                formatted.append(f"🕸️ {line}")
            elif any(word in line.lower() for word in ["эмпати", "забот", "добр"]):
                formatted.append(f"💚 {line}")
            else:
                formatted.append(f"🎭 {line}")

        return '\n'.join(formatted[:6])

    def _format_feature_content(self, content: str) -> str:
        """Format facial feature content with anatomical focus."""
        lines = content.split('\n')
        formatted = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Apply feature-specific formatting
            if any(word in line.lower() for word in ["симметр", "пропорц", "гармон"]):
                formatted.append(f"⚖️ {line}")
            elif any(word in line.lower() for word in ["выражен", "напряж", "интенсивн"]):
                formatted.append(f"🎯 {line}")
            else:
                formatted.append(f"🔸 {line}")

        return '\n'.join(formatted[:6])

    def _format_section_content(self, content: str) -> str:
        """Format section content with enhanced Telegram-native visual structure."""
        lines = content.split('\n')
        formatted_lines = []

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            # Get contextual emoji for this line
            context_emoji = self._get_contextual_emoji(line)

            # Determine content type and apply appropriate formatting
            if any(keyword in line.lower() for keyword in ["риск", "опасн", "угроз", "предостереж"]):
                # High-risk content with warning formatting
                formatted_line = f"🚨 {self._create_visual_box(line, 'warning')}"
            elif any(keyword in line.lower() for keyword in ["позитив", "хорош", "добр", "спокой"]):
                # Positive content with success formatting
                formatted_line = f"✅ {self._create_visual_box(line, 'success')}"
            elif any(keyword in line.lower() for keyword in ["совет", "рекомендац", "предложен"]):
                # Advice content with info formatting
                formatted_line = f"💡 {self._create_visual_box(line, 'info')}"
            elif line.startswith(('•', '-', '*', '·')):
                # Enhanced bullet point formatting
                clean_line = line.lstrip('•-*· ')
                bullet_emoji = self._get_bullet_emoji(i)
                formatted_line = f"{bullet_emoji} {clean_line}"
            else:
                # General content with contextual emoji
                formatted_line = f"{context_emoji} {line}"

            # Apply smart wrapping for long lines
            if len(formatted_line) > 80:
                wrapped = self._wrap_line_enhanced(formatted_line, 80)
                formatted_lines.extend(wrapped)
            else:
                formatted_lines.append(formatted_line)

        # Limit to 8 lines per section for better readability
        return '\n'.join(formatted_lines[:8])

    def _create_visual_box(self, text: str, box_type: str = "default") -> str:
        """Create a visual text box using Unicode characters."""
        if box_type == "warning":
            return f"⚠️ ▌{text}"
        elif box_type == "success":
            return f"✅ ▌{text}"
        elif box_type == "info":
            return f"💡 ▌{text}"
        else:
            return f"▫️ ▌{text}"

    def _get_bullet_emoji(self, index: int) -> str:
        """Get varied bullet emojis for visual appeal."""
        bullet_emojis = ["🔸", "🔹", "🔺", "🔻", "🔶", "🔷", "⬥", "⬦"]
        return bullet_emojis[index % len(bullet_emojis)]

    def _wrap_line_enhanced(self, line: str, max_length: int) -> list:
        """Enhanced line wrapping with visual continuity."""
        if len(line) <= max_length:
            return [line]

        # Extract emoji prefix if present
        words = line.split()
        emoji_prefix = ""
        start_index = 0

        # Check if first word is an emoji
        if words and len(words[0]) <= 2:
            emoji_prefix = words[0] + " "
            start_index = 1

        # Wrap remaining words
        wrapped = []
        current = []
        current_length = len(emoji_prefix)

        for word in words[start_index:]:
            if current_length + len(word) + 1 <= max_length:
                current.append(word)
                current_length += len(word) + 1
            else:
                if current:
                    wrapped.append(emoji_prefix + ' '.join(current))
                current = [word]
                current_length = len(emoji_prefix) + len(word)
                # For continuation lines, use a continuation indicator
                emoji_prefix = "  ↳ "

        if current:
            wrapped.append(emoji_prefix + ' '.join(current))

        return wrapped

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
        """Create a simple formatted version as fallback with enhanced Telegram formatting."""
        nickname = structured_data.get("nickname", "Анализируемый")
        risk_level = structured_data.get("risk_level", "MEDIUM")
        confidence = structured_data.get("confidence_score", 75)
        risk_visual = self.risk_visual.get(risk_level, self.risk_visual["UNKNOWN"])
        formatter = TelegramNativeFormatter()

        # Convert any remaining markdown in raw analysis
        clean_analysis = formatter.convert_markdown_to_native(raw_analysis[:3500])

        message = f"""🔍 {self._to_telegram_native('АНАЛИЗ ЗАВЕРШЕН', 'header')} 🔍

👤 {self._to_telegram_native('СУБЪЕКТ', 'section')}
📛 ｢{nickname}｣

📊 {self._to_telegram_native('УРОВЕНЬ РИСКА', 'section')}
{risk_visual['icon']} {risk_visual['emoji']} {risk_visual['text']}

🎯 {self._to_telegram_native('ТОЧНОСТЬ', 'section')}
{self._create_confidence_visual(confidence)}

{self._create_visual_separator('double')}

{self._enhance_analysis_content(clean_analysis)}

{self._create_visual_separator('double')}

💡 {self._to_telegram_native('ПОМНИТЕ', 'highlight')}
🔸 Это один из инструментов безопасности
🔸 Всегда доверяйте своей интуиции"""

        return message

    def _enhance_analysis_content(self, content: str) -> str:
        """Enhance analysis content with contextual emojis and formatting."""
        lines = content.split('\n')
        enhanced_lines = []

        for line in lines:
            if not line.strip():
                continue

            # Add contextual emoji based on content
            emoji = self._get_contextual_emoji(line)

            # Apply formatting based on content type
            if any(word in line.lower() for word in ["риск", "опасн", "осторожн"]):
                enhanced_line = f"⚠️ {line.strip()}"
            elif any(word in line.lower() for word in ["позитив", "хорош", "спокой"]):
                enhanced_line = f"✅ {line.strip()}"
            elif line.strip().startswith(('•', '-', '*')):
                # Clean and format bullet points
                clean_line = line.strip().lstrip('•-* ')
                enhanced_line = f"🔸 {clean_line}"
            else:
                enhanced_line = f"{emoji} {line.strip()}"

            enhanced_lines.append(enhanced_line)

        return '\n'.join(enhanced_lines)

    def _create_content_card(self, title: str, content: str, card_type: str = "default") -> str:
        """Create a visually structured content card."""
        card_emojis = {
            "analysis": "🧠",
            "warning": "⚠️",
            "success": "✅",
            "info": "💡",
            "feature": "🎯",
            "behavior": "🎭",
            "risk": "🚨",
            "default": "📌"
        }

        emoji = card_emojis.get(card_type, card_emojis["default"])
        border_style = self._get_card_border(card_type)

        card = f"{border_style}\n"
        card += f"{emoji} {self._to_telegram_native(title, 'section')}\n"
        card += f"{self._create_visual_separator('dotted')}\n\n"

        # Format content with enhanced structure
        formatted_content = self._structure_card_content(content)
        card += formatted_content + "\n"
        card += f"{border_style}"

        return card

    def _get_card_border(self, card_type: str) -> str:
        """Get appropriate border style for card type."""
        borders = {
            "warning": "🔴" + "▔" * 22 + "🔴",
            "success": "🟢" + "▔" * 22 + "🟢",
            "info": "🔵" + "▔" * 22 + "🔵",
            "risk": "⛔" + "▔" * 22 + "⛔",
            "default": "⬜" + "▔" * 22 + "⬜"
        }
        return borders.get(card_type, borders["default"])

    def _structure_card_content(self, content: str) -> str:
        """Structure content within a card for optimal readability."""
        if not content.strip():
            return ""

        lines = content.split('\n')
        structured = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Apply content-aware structuring
            if len(line) > 60:
                # Break long lines into more readable chunks
                chunks = self._break_into_chunks(line, 60)
                for i, chunk in enumerate(chunks):
                    if i == 0:
                        structured.append(f"▪️ {chunk}")
                    else:
                        structured.append(f"   ↳ {chunk}")
            else:
                structured.append(f"▪️ {line}")

        return '\n'.join(structured[:6])  # Limit for card readability

    def _break_into_chunks(self, text: str, max_length: int) -> list:
        """Break text into readable chunks at natural boundaries."""
        if len(text) <= max_length:
            return [text]

        chunks = []
        current_chunk = ""
        sentences = text.split('. ')

        for sentence in sentences:
            if len(current_chunk + sentence + '. ') <= max_length:
                current_chunk += sentence + '. '
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + '. '

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def _create_summary_box(self, risk_level: str, key_points: list) -> str:
        """Create a visual summary box with key insights."""
        risk_visual = self.risk_visual.get(risk_level, self.risk_visual["UNKNOWN"])

        summary = f"╭{'─' * 23}╮\n"
        summary += f"│ {self._to_telegram_native('КЛЮЧЕВЫЕ ВЫВОДЫ', 'highlight')[:20].ljust(21)} │\n"
        summary += f"├{'─' * 23}┤\n"

        # Add risk level
        summary += f"│ {risk_visual['icon']} Риск: {risk_visual['text'][:15].ljust(15)} │\n"

        # Add key points (max 3 for summary)
        for i, point in enumerate(key_points[:3]):
            point_short = point[:18] + "..." if len(point) > 18 else point.ljust(21)
            summary += f"│ {i+1}. {point_short} │\n"

        summary += f"╰{'─' * 23}╯"

        return summary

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

        # Always try to include safety reminder - native format
        if "💡 ✨ ПОМНИТЕ ✨" not in truncated:
            truncated += "\n\n💡 ✨ ПОМНИТЕ ✨ доверяйте своей интуиции"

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

    def _to_telegram_native(self, text: str, style: str = "bold") -> str:
        """
        Convert text to Telegram-native formatting without markdown dependencies.

        Args:
            text: Text to format
            style: Formatting style ('bold', 'italic', 'mono', 'emphasis')

        Returns:
            Formatted text using Unicode alternatives
        """
        if style == "bold":
            # Use Unicode bold characters where possible or emoji emphasis
            return f"⚡ {text.upper()} ⚡"
        elif style == "italic":
            # Use special Unicode or emoji emphasis for italics
            return f"✨ {text} ✨"
        elif style == "mono":
            # Use monospace indicators
            return f"｢{text}｣"
        elif style == "emphasis":
            # Use emoji-based emphasis
            return f"🔸 {text}"
        elif style == "header":
            # Header style with decorative elements
            return f"═══ {text.upper()} ═══"
        elif style == "section":
            # Section header style
            return f"▫️ {text.upper()}"
        elif style == "highlight":
            # Highlight important information
            return f"🎯 {text}"
        else:
            return text

    def _create_visual_separator(self, style: str = "thick") -> str:
        """Create visual separators using Unicode characters."""
        if style == "thick":
            return "━━━━━━━━━━━━━━━━━━━━━━━━━"
        elif style == "double":
            return "═════════════════════════"
        elif style == "dotted":
            return "┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈"
        elif style == "wave":
            return "～～～～～～～～～～～～～～～～～～～～～～～～～"
        else:
            return "─────────────────────────"

    def _create_confidence_visual(self, confidence: int) -> str:
        """Create a visual confidence indicator using emojis and Unicode."""
        filled = int(confidence / 10)
        empty = 10 - filled

        # Use different fill characters for visual appeal
        filled_char = "🟦"
        empty_char = "⬜"

        bar = filled_char * filled + empty_char * empty
        percentage_emoji = "📊" if confidence >= 80 else "📈" if confidence >= 60 else "📉"

        return f"{percentage_emoji} {bar} {confidence}%"

    def _get_contextual_emoji(self, content: str, context_type: str = "neutral_traits") -> str:
        """Get contextual emoji based on content analysis."""
        content_lower = content.lower()

        # Analyze content for emotional/behavioral context
        if any(word in content_lower for word in ["опасн", "агресс", "риск", "угроз", "манипул"]):
            context_type = "negative_traits"
        elif any(word in content_lower for word in ["позитив", "хорош", "добр", "надежн", "спокой"]):
            context_type = "positive_traits"
        elif any(word in content_lower for word in ["поведен", "характер", "личност"]):
            context_type = "behavioral"
        elif any(word in content_lower for word in ["психолог", "эмоци", "мышлен"]):
            context_type = "psychological"
        elif any(word in content_lower for word in ["безопасн", "защит", "совет"]):
            context_type = "safety_advice"
        elif any(word in content_lower for word in ["отношен", "партнер", "близост"]):
            context_type = "relationship"

        emoji_set = self.contextual_emojis.get(context_type, self.contextual_emojis["neutral_traits"])
        # Return first emoji from the set for consistency
        return emoji_set[0] if emoji_set else "📌"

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