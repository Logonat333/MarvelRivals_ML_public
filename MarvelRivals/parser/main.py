# main.py

import re
import logging
from scraper import RivalMetaScraper
from io_utils import save_to_excel

def main():
    name = input("Введите никнейм игрока: ").strip()
    if not name:
        print("Никнейм не указан — выхожу.")
        return

    scraper = RivalMetaScraper()
    url = scraper.find_player_url(name)
    m = re.search(r"/player/(\d+)", url)
    if not m:
        logging.error("Не получилось извлечь player_id.")
        scraper.close()
        return
    player_id = m.group(1)

    scraper.open(url)
    matches, players = scraper.scrape_matches()
    scraper.close()

    path = save_to_excel(player_id, matches, players)
    logging.info(f"Сохранено в {path}")

if __name__ == "__main__":
    main()
