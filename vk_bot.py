import re
import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from steam_api import SteamAPI
from database import Database
from formatter import GameFormatter

class VKBot:
    def __init__(self, vk_token: str, group_id: int, steam_api: SteamAPI, db: Database):
        self.vk_session = vk_api.VkApi(token=vk_token)
        self.vk = self.vk_session.get_api()
        self.group_id = group_id
        self.longpoll = VkBotLongPoll(self.vk_session, group_id)
        self.steam = steam_api
        self.db = db
        self.formatter = GameFormatter()
        self.main_keyboard = self.formatter.get_main_keyboard()

    def send_message(self, user_id: int, text: str, keyboard=None):
        if keyboard is None:
            keyboard = self.main_keyboard
        self.vk.messages.send(
            user_id=user_id,
            message=text[:4096],
            keyboard=keyboard.get_keyboard() if keyboard else None,
            random_id=0
        )

    def _extract_app_id_from_text(self, text: str) -> int:
        """Пытается извлечь App ID из текста вида 'Название (123)'."""
        match = re.search(r'\((\d+)\)$', text)
        if match:
            return int(match.group(1))
        return None

    def handle_message(self, event):
        user_id = event.obj.message['from_id']
        text = event.obj.message['text'].strip()
        if not text:
            return

        # Сохраняем пользователя
        self.db.save_user(user_id)

        # Обработка кнопок главного меню
        button_actions = {
            '🔍 Поиск игры': '/search',
            '🕒 Последние запросы': '/recent',
            '📊 Моя статистика': '/stats',
            '🔥 Топ запросов': '/top',
            '❓ Помощь': '/start'
        }
        if text in button_actions:
            self.handle_command(user_id, button_actions[text])
            return

        # Обычные команды с "/"
        if text.startswith('/'):
            self.handle_command(user_id, text)
            return

        # Проверяем, не является ли текст кнопкой из списка игр (например "Dota 2 (570)")
        app_id = self._extract_app_id_from_text(text)
        if app_id is not None:
            game = self.steam.build_game_info(app_id)
            if game:
                reply = self.formatter.format_single(game)
                self.db.save_search(user_id, text, 1)
            else:
                reply = self.formatter.error_message("Игра с таким App ID не найдена.")
                self.db.save_search(user_id, text, 0)
            self.send_message(user_id, reply)
            return

        # Если число — ищем по App ID (просто цифры)
        if text.isdigit():
            app_id = int(text)
            game = self.steam.build_game_info(app_id)
            if game:
                reply = self.formatter.format_single(game)
                self.db.save_search(user_id, text, 1)
            else:
                reply = self.formatter.error_message("Игра с таким App ID не найдена.")
                self.db.save_search(user_id, text, 0)
            self.send_message(user_id, reply)
            return

        # Поиск по названию
        try:
            games = self.steam.search_and_get_info(text)
        except Exception as e:
            self.send_message(user_id, self.formatter.error_message(str(e)))
            return

        if games is None:
            reply = self.formatter.error_message("Игра не найдена. Попробуйте уточнить название.")
            self.db.save_search(user_id, text, 0)
            self.send_message(user_id, reply)
        elif len(games) == 1:
            reply = self.formatter.format_single(games[0])
            self.db.save_search(user_id, text, 1)
            self.send_message(user_id, reply)
        else:
            # Несколько результатов – отправляем с клавиатурой
            reply, keyboard = self.formatter.format_list_with_keyboard(games, text)
            self.db.save_search(user_id, text, len(games))
            self.send_message(user_id, reply, keyboard)

    def handle_command(self, user_id: int, command: str):
        cmd = command.lower().split()[0]
        if cmd == '/start':
            reply = self.formatter.help_message()
        elif cmd == '/search':
            reply = self.formatter.search_prompt()
        elif cmd == '/recent':
            searches = self.db.get_recent_searches(user_id)
            reply = self.formatter.format_recent_searches(searches)
        elif cmd == '/stats':
            stats = self.db.get_user_stats(user_id)
            if stats:
                reply = self.formatter.format_user_stats(stats)
            else:
                reply = self.formatter.error_message("Не удалось найти статистику.")
        elif cmd == '/top':
            top = self.db.get_popular_queries()
            reply = self.formatter.format_popular_queries(top)
        else:
            reply = self.formatter.error_message("Неизвестная команда. Используйте кнопки или /start.")
        self.send_message(user_id, reply)

    def run(self):
        print("🤖 Бот с БД и клавиатурами запущен и ожидает сообщений...")
        for event in self.longpoll.listen():
            if event.type == VkBotEventType.MESSAGE_NEW and event.from_user:
                self.handle_message(event)