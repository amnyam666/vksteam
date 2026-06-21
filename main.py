from config import VK_TOKEN, GROUP_ID, STEAM_API_KEY, DB_PATH
from database import Database
from steam_api import SteamAPI
from vk_bot import VKBot

def main():
    db = Database(DB_PATH)
    steam = SteamAPI(api_key=STEAM_API_KEY, db=db)
    bot = VKBot(vk_token=VK_TOKEN, group_id=GROUP_ID, steam_api=steam, db=db)
    bot.run()

if __name__ == "__main__":
    main()