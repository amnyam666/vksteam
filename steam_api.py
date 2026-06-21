import re
import requests
from typing import List, Optional
from models import GameInfo
from database import Database

class SteamAPI:
    SEARCH_URL = "https://store.steampowered.com/api/storesearch/"
    DETAILS_URL = "https://store.steampowered.com/api/appdetails/"

    def __init__(self, api_key: str, db: Database):
        self.api_key = api_key
        self.db = db

    def search_game(self, query: str) -> List[dict]:
        params = {"term": query, "l": "russian", "cc": "RU"}
        resp = requests.get(self.SEARCH_URL, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json().get("items", [])

    def get_details(self, app_id: int) -> Optional[dict]:
        params = {"appids": app_id, "l": "russian", "cc": "RU"}
        resp = requests.get(self.DETAILS_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if str(app_id) not in data or not data[str(app_id)].get("success"):
            return None
        return data[str(app_id)]["data"]

    def _clean_html(self, text: str) -> str:
        if not text:
            return ""
        text = text.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
        text = re.sub(r'<[^>]+>', '', text)
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        return '\n'.join(lines)

    def _split_requirements_text(self, text: str) -> List[str]:
        """
        Разбивает текст требований на отдельные пункты.
        Ищет ключевые слова: ОС, Процессор, Оперативная память, Видеокарта, DirectX, Место на диске.
        """
        if not text:
            return []
        # Убираем возможный префикс "Минимальные:" или "Рекомендуемые:" в начале
        text = re.sub(r'^(Минимальные|Рекомендуемые)\s*:\s*', '', text.strip(), flags=re.IGNORECASE)
        # Паттерн для поиска ключевых слов с двоеточием (регистронезависимо)
        # Ищем позиции ключевых слов
        keywords = [
            r'ОС\s*:',
            r'Операционная система\s*:',
            r'Процессор\s*:',
            r'CPU\s*:',
            r'Оперативная память\s*:',
            r'ОЗУ\s*:',
            r'RAM\s*:',
            r'Видеокарта\s*:',
            r'GPU\s*:',
            r'DirectX\s*:',
            r'Место на диске\s*:',
            r'HDD\s*:',
            r'SSD\s*:'
        ]
        # Собираем все вхождения с позициями
        matches = []
        for kw in keywords:
            for m in re.finditer(kw, text, re.IGNORECASE):
                matches.append((m.start(), m.group()))
        if not matches:
            # Если ключевые слова не найдены, просто разбиваем по точкам или запятым
            # но лучше вернуть как есть
            return [text]
        # Сортируем по позиции
        matches.sort(key=lambda x: x[0])
        # Формируем части
        parts = []
        last_pos = 0
        for pos, kw in matches:
            if pos > last_pos:
                part = text[last_pos:pos].strip()
                if part:
                    parts.append(part)
            last_pos = pos
        # Добавляем последний фрагмент после последнего ключевого слова
        if last_pos < len(text):
            parts.append(text[last_pos:].strip())
        # Если parts пуст, значит ключевые слова были в самом начале, но ничего не собралось
        if not parts:
            return [text]
        # Теперь объединяем ключевое слово с его содержимым (которое следует до следующего ключевого слова)
        # У нас есть список parts, где каждый элемент — текст перед ключевым словом.
        # Но мы хотим, чтобы каждый пункт начинался с ключевого слова.
        # Перестраиваем: берём каждое ключевое слово + следующий за ним текст до следующего ключевого слова.
        items = []
        for i, (pos, kw) in enumerate(matches):
            start = pos
            end = matches[i+1][0] if i+1 < len(matches) else len(text)
            item = text[start:end].strip()
            items.append(item)
        return items

    def _format_requirements_section(self, req_text: str) -> str:
        if not req_text:
            return "Не указаны"
        items = self._split_requirements_text(req_text)
        if not items:
            return "Не указаны"
        formatted = [f"• {item}" for item in items if item]
        return '\n'.join(formatted)

    def _parse_requirements(self, details: dict) -> str:
        req_data = details.get("pc_requirements")
        if not req_data:
            return "Не указаны"

        min_req = ""
        rec_req = ""

        if isinstance(req_data, dict):
            if req_data.get("minimum"):
                min_req = self._clean_html(req_data["minimum"])
            if req_data.get("recommended"):
                rec_req = self._clean_html(req_data["recommended"])
        elif isinstance(req_data, str):
            min_req = self._clean_html(req_data)

        parts = []
        if min_req:
            parts.append("🟢 Минимальные:\n" + self._format_requirements_section(min_req))
        if rec_req:
            parts.append("🔵 Рекомендуемые:\n" + self._format_requirements_section(rec_req))

        return "\n\n".join(parts) if parts else "Не указаны"

    def build_game_info(self, app_id: int, force_refresh: bool = False) -> Optional[GameInfo]:
        if not force_refresh:
            cached = self.db.get_cached_game(app_id)
            if cached:
                return cached

        details = self.get_details(app_id)
        if not details:
            return None

        price = "Бесплатно"
        if details.get("is_free"):
            price = "Бесплатно"
        elif details.get("price_overview"):
            p = details["price_overview"]
            price = p.get("final_formatted", f"{p.get('final', 0)/100:.2f} {p.get('currency', 'USD')}")

        metacritic = "Нет"
        if details.get("metacritic"):
            metacritic = f"{details['metacritic']['score']}/100"

        description = self._clean_html(details.get("short_description", "Описание отсутствует."))
        genres = [g["description"] for g in details.get("genres", [])]
        developers = details.get("developers", ["Не указан"])
        publishers = details.get("publishers", ["Не указан"])
        release_date = details.get("release_date", {}).get("date", "Неизвестно")
        store_url = f"https://store.steampowered.com/app/{app_id}/"
        requirements = self._parse_requirements(details)

        game = GameInfo(
            app_id=app_id,
            name=details["name"],
            price=price,
            metacritic=metacritic,
            description=description,
            genres=genres,
            developers=developers,
            publishers=publishers,
            release_date=release_date,
            store_url=store_url,
            requirements=requirements,
            header_image=details.get("header_image")
        )

        self.db.save_game_cache(game)
        return game

    def search_and_get_info(self, query: str) -> Optional[List[GameInfo]]:
        items = self.search_game(query)
        if not items:
            return None
        result = []
        for item in items[:5]:
            info = self.build_game_info(item["id"])
            if info:
                result.append(info)
        return result if result else None