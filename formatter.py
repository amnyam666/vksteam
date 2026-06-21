from typing import List, Dict, Tuple
from datetime import datetime
from models import GameInfo
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

class GameFormatter:
    @staticmethod
    def _truncate_text(text: str, max_len: int = 40) -> str:
        if len(text) <= max_len:
            return text
        return text[:max_len-3] + "..."

    @staticmethod
    def format_single(game: GameInfo) -> str:
        msg = f"🎮 {game.name}\n"
        msg += f"🆔 App ID: {game.app_id}\n"
        msg += f"💰 Цена: {game.price}\n"
        msg += f"⭐ Оценка (Metacritic): {game.metacritic}\n"
        msg += f"📅 Релиз: {game.release_date}\n"
        msg += f"🏷️ Жанры: {', '.join(game.genres[:3])}\n"
        msg += f"👨‍💻 Разработчик: {', '.join(game.developers)}\n"
        msg += f"📦 Издатель: {', '.join(game.publishers)}\n"
        msg += f"\n📝 {game.description}\n"
        msg += f"\n🔗 {game.store_url}"
        if game.requirements and game.requirements != "Не указаны":
            msg += f"\n\n💻 Системные требования:\n{game.requirements}"
        return msg

    @staticmethod
    def format_list_with_keyboard(games: List[GameInfo], query: str) -> Tuple[str, VkKeyboard]:
        text = f"🔍 Найдено несколько игр по запросу «{query}»:\n\n"
        keyboard = VkKeyboard(one_time=True)

        for i, game in enumerate(games, 1):
            id_part = f" ({game.app_id})"
            # Максимальная длина для названия с учётом ID
            max_name_len = 40 - len(id_part)
            if max_name_len < 10:
                # если ID слишком длинный (маловероятно), показываем только ID
                button_text = str(game.app_id)
            else:
                if len(game.name) > max_name_len:
                    truncated_name = game.name[:max_name_len-3] + "..."
                else:
                    truncated_name = game.name
                button_text = f"{truncated_name}{id_part}"
                # финальная проверка (если вдруг всё равно больше 40)
                if len(button_text) > 40:
                    button_text = str(game.app_id)

            keyboard.add_button(button_text, color=VkKeyboardColor.PRIMARY)
            if i < len(games):
                keyboard.add_line()

        text += "\n✏️ Или напишите точное название или App ID."
        return text, keyboard

    @staticmethod
    def format_recent_searches(searches: List[Dict]) -> str:
        if not searches:
            return "📭 У вас пока нет запросов."
        msg = "🕒 Ваши последние запросы:\n\n"
        for s in searches:
            ts = datetime.fromisoformat(s['timestamp']).strftime("%d.%m %H:%M")
            msg += f"• «{s['query']}» — найдено {s['results_count']} игр ({ts})\n"
        return msg

    @staticmethod
    def format_popular_queries(queries: List[Dict]) -> str:
        if not queries:
            return "📊 Пока нет популярных запросов."
        msg = "🔥 Топ запросов:\n\n"
        for i, q in enumerate(queries, 1):
            msg += f"{i}. «{q['query']}» — {q['count']} раз(а)\n"
        return msg

    @staticmethod
    def format_user_stats(stats: Dict) -> str:
        first = datetime.fromisoformat(stats['first_seen']).strftime("%d.%m.%Y")
        last = datetime.fromisoformat(stats['last_seen']).strftime("%d.%m.%Y %H:%M")
        return (
            f"📊 Ваша статистика:\n"
            f"• Всего запросов: {stats['search_count']}\n"
            f"• Впервые: {first}\n"
            f"• Последний раз: {last}"
        )

    @staticmethod
    def error_message(text: str) -> str:
        return f"❌ {text}"

    @staticmethod
    def help_message() -> str:
        return (
            "👋 Привет! Я бот для поиска игр в Steam.\n\n"
            "📌 Просто напиши название игры — я найду её и покажу информацию.\n"
            "📌 Если ввести число — буду искать по App ID.\n\n"
            "Используйте кнопки ниже или команды:\n"
            "/search — начать поиск\n"
            "/recent — последние 5 запросов\n"
            "/stats — твоя статистика\n"
            "/top — популярные запросы среди всех\n"
        )

    @staticmethod
    def search_prompt() -> str:
        return "🔍 Введите название игры или её App ID (число), и я найду информацию в Steam."

    @staticmethod
    def get_main_keyboard():
        keyboard = VkKeyboard(one_time=False)
        keyboard.add_button('🔍 Поиск игры', color=VkKeyboardColor.PRIMARY)
        keyboard.add_button('🕒 Последние запросы', color=VkKeyboardColor.SECONDARY)
        keyboard.add_line()
        keyboard.add_button('📊 Моя статистика', color=VkKeyboardColor.SECONDARY)
        keyboard.add_button('🔥 Топ запросов', color=VkKeyboardColor.SECONDARY)
        keyboard.add_line()
        keyboard.add_button('❓ Помощь', color=VkKeyboardColor.NEGATIVE)
        return keyboard