import sqlite3
from typing import List, Optional, Dict
from datetime import datetime
from models import GameInfo

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_tables()
        self._migrate()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_tables(self):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    search_count INTEGER DEFAULT 0
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    query TEXT,
                    results_count INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(user_id)
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS game_cache (
                    app_id INTEGER PRIMARY KEY,
                    name TEXT,
                    price TEXT,
                    metacritic TEXT,
                    description TEXT,
                    genres TEXT,
                    developers TEXT,
                    publishers TEXT,
                    release_date TEXT,
                    requirements TEXT,
                    header_image TEXT,
                    store_url TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            cur.execute('CREATE INDEX IF NOT EXISTS idx_history_user ON search_history(user_id)')
            cur.execute('CREATE INDEX IF NOT EXISTS idx_history_query ON search_history(query)')
            conn.commit()

    def _migrate(self):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(game_cache)")
            columns = [col[1] for col in cur.fetchall()]
            if 'store_url' not in columns:
                cur.execute("ALTER TABLE game_cache ADD COLUMN store_url TEXT")
                conn.commit()
                print("✅ Добавлена колонка store_url")

    # ---------- Пользователи ----------
    def save_user(self, user_id: int):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                INSERT INTO users (user_id, last_seen, search_count)
                VALUES (?, CURRENT_TIMESTAMP, 1)
                ON CONFLICT(user_id) DO UPDATE SET
                    last_seen = CURRENT_TIMESTAMP,
                    search_count = search_count + 1
            ''', (user_id,))
            conn.commit()

    def get_user_stats(self, user_id: int) -> Optional[Dict]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('SELECT search_count, first_seen, last_seen FROM users WHERE user_id = ?', (user_id,))
            row = cur.fetchone()
            if row:
                return {
                    'search_count': row[0],
                    'first_seen': row[1],
                    'last_seen': row[2]
                }
            return None

    # ---------- История ----------
    def save_search(self, user_id: int, query: str, results_count: int):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                INSERT INTO search_history (user_id, query, results_count)
                VALUES (?, ?, ?)
            ''', (user_id, query, results_count))
            conn.commit()

    def get_recent_searches(self, user_id: int, limit: int = 5) -> List[Dict]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                SELECT query, results_count, timestamp
                FROM search_history
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (user_id, limit))
            rows = cur.fetchall()
            return [{'query': r[0], 'results_count': r[1], 'timestamp': r[2]} for r in rows]

    def get_popular_queries(self, limit: int = 5) -> List[Dict]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                SELECT query, COUNT(*) as cnt
                FROM search_history
                GROUP BY query
                ORDER BY cnt DESC
                LIMIT ?
            ''', (limit,))
            rows = cur.fetchall()
            return [{'query': r[0], 'count': r[1]} for r in rows]

    # ---------- Кэш игр ----------
    def get_cached_game(self, app_id: int) -> Optional[GameInfo]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                SELECT app_id, name, price, metacritic, description, genres,
                       developers, publishers, release_date, requirements, header_image, store_url
                FROM game_cache
                WHERE app_id = ?
            ''', (app_id,))
            row = cur.fetchone()
            if row:
                columns = ['app_id', 'name', 'price', 'metacritic', 'description',
                           'genres', 'developers', 'publishers', 'release_date',
                           'requirements', 'header_image', 'store_url']
                data = dict(zip(columns, row))
                return GameInfo.from_dict(data)
            return None

    def save_game_cache(self, game: GameInfo):
        with self._get_connection() as conn:
            cur = conn.cursor()
            data = game.to_dict()
            cur.execute('''
                INSERT OR REPLACE INTO game_cache (
                    app_id, name, price, metacritic, description, genres,
                    developers, publishers, release_date, requirements, header_image, store_url,
                    last_updated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (
                data['app_id'], data['name'], data['price'], data['metacritic'],
                data['description'], data['genres'], data['developers'],
                data['publishers'], data['release_date'], data['requirements'],
                data['header_image'], data['store_url']
            ))
            conn.commit()