import os
from dotenv import load_dotenv

load_dotenv()  # Загружаем переменные из .env

VK_TOKEN = os.getenv("VK_TOKEN", "vk1.a.usmLO9ETWFgV8fVWYBI2joX3OF8p5srKJpC7KKNd4SBMHgLTvg5gwKHXSfLO5lGK6OSji14b3rjqtKHG47TBgptlPiVTzs_pwd204749Ng0fBN9-7vtaRVe0iSefpeBmX-ue6sWtj0rXswnOpWPfPlVuCZGoGeezjndzPxoalFZZzkNoYAF18Q9V9SmITk6SOuxYJ_K51Zx-ethuwD18SQ")
GROUP_ID = int(os.getenv("GROUP_ID", 239685892))
STEAM_API_KEY = os.getenv("STEAM_API_KEY", "")
DB_PATH = os.getenv("DB_PATH", "steam_bot.db")