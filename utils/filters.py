"""Фильтры для поиска упоминаний."""
import re
from typing import List, Optional
import logging

logger = logging.getLogger("museum_bot.filters")


class KeywordFilter:
    """Фильтр для поиска ключевых слов в текстах."""

    def __init__(self, keywords: List[str], case_sensitive: bool = False):
        """
        Инициализация фильтра.

        Args:
            keywords: список ключевых слов для поиска
            case_sensitive: учитывать регистр при поиске
        """
        self.keywords = keywords
        self.case_sensitive = case_sensitive
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Компилирует регулярные выражения для ключевых слов."""
        self.patterns = []

        for keyword in self.keywords:
            # Экранируем специальные символы
            escaped_keyword = re.escape(keyword)

            # Создаем паттерн с границами слов
            pattern = rf'\b{escaped_keyword}\b'

            # Компилируем с учетом регистра
            flags = 0 if self.case_sensitive else re.IGNORECASE
            try:
                compiled_pattern = re.compile(pattern, flags)
                self.patterns.append((keyword, compiled_pattern))
            except re.error as e:
                logger.error(f"Ошибка компиляции паттерна для '{keyword}': {e}")

    def add_keyword(self, keyword: str) -> None:
        """
        Добавляет новое ключевое слово.

        Args:
            keyword: ключевое слово для добавления
        """
        if keyword not in self.keywords:
            self.keywords.append(keyword)
            self._compile_patterns()
            logger.info(f"Добавлено ключевое слово: {keyword}")

    def remove_keyword(self, keyword: str) -> bool:
        """
        Удаляет ключевое слово.

        Args:
            keyword: ключевое слово для удаления

        Returns:
            True если слово было удалено, False если не найдено
        """
        if keyword in self.keywords:
            self.keywords.remove(keyword)
            self._compile_patterns()
            logger.info(f"Удалено ключевое слово: {keyword}")
            return True
        return False

    def search(self, text: str) -> Optional[List[str]]:
        """
        Ищет ключевые слова в тексте.

        Args:
            text: текст для поиска

        Returns:
            Список найденных ключевых слов или None
        """
        if not text:
            return None

        found_keywords = []

        for keyword, pattern in self.patterns:
            if pattern.search(text):
                found_keywords.append(keyword)

        return found_keywords if found_keywords else None

    def matches(self, text: str) -> bool:
        """
        Проверяет, содержит ли текст хотя бы одно ключевое слово.

        Args:
            text: текст для проверки

        Returns:
            True если найдено хотя бы одно ключевое слово
        """
        return self.search(text) is not None

    def get_keywords(self) -> List[str]:
        """
        Возвращает список всех ключевых слов.

        Returns:
            Список ключевых слов
        """
        return self.keywords.copy()

    def extract_context(
        self,
        text: str,
        max_length: int = 200,
        keyword: Optional[str] = None
    ) -> Optional[str]:
        """
        Извлекает контекст вокруг найденного ключевого слова.

        Args:
            text: исходный текст
            max_length: максимальная длина контекста
            keyword: конкретное ключевое слово (если None, берется первое найденное)

        Returns:
            Контекст вокруг ключевого слова или None
        """
        if not text:
            return None

        # Находим все ключевые слова
        found = self.search(text)
        if not found:
            return None

        # Выбираем ключевое слово
        target_keyword = keyword if keyword in found else found[0]

        # Находим позицию ключевого слова
        for kw, pattern in self.patterns:
            if kw == target_keyword:
                match = pattern.search(text)
                if match:
                    start_pos = match.start()
                    end_pos = match.end()

                    # Вычисляем границы контекста
                    context_start = max(0, start_pos - max_length // 2)
                    context_end = min(len(text), end_pos + max_length // 2)

                    # Извлекаем контекст
                    context = text[context_start:context_end].strip()

                    # Добавляем многоточие если нужно
                    if context_start > 0:
                        context = "..." + context
                    if context_end < len(text):
                        context = context + "..."

                    return context

        return None

    def highlight_keywords(self, text: str, highlight_format: str = "**{}**") -> str:
        """
        Выделяет ключевые слова в тексте.

        Args:
            text: исходный текст
            highlight_format: формат выделения (по умолчанию жирный в Markdown)

        Returns:
            Текст с выделенными ключевыми словами
        """
        if not text:
            return text

        result = text

        for keyword, pattern in self.patterns:
            # Заменяем найденные вхождения
            result = pattern.sub(
                lambda m: highlight_format.format(m.group(0)),
                result
            )

        return result
