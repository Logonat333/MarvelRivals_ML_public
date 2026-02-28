# pagination_test.py

import logging
import os
import json
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# Настройки
PLAYER_URL = "https://rivalsmeta.com/player/832471446"
DATA_DIR = "/Users/grant/Documents/MR/ML_MR_v1/data"  # куда сохранять JSON-ы матчей

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

def load_all_match_urls(page):
    logging.info("Открываем страницу игрока: %s", PLAYER_URL)
    page.goto(PLAYER_URL, wait_until="networkidle")
    # дождаться, пока появится раздел Match History
    logging.info("Ждём появления раздела Match History...")
    page.wait_for_selector("text=Match History", timeout=10000)

    # подгружаем все матчи, кликая Show More до исчезновения кнопки
    while True:
        try:
            btn = page.query_selector("text=Show More")
            if not btn:
                logging.info("Кнопки «Show More» нет — все матчи подгружены")
                break
            logging.info("Нажимаем «Show More»…")
            btn.click()
            # даем время на подгрузку новых элементов
            page.wait_for_timeout(2000)
        except PlaywrightTimeoutError:
            logging.warning("Не удалось дождаться клика или подгрузки — выходим")
            break
        except Exception as e:
            logging.warning("При клике Show More произошла ошибка: %s", e)
            break

    # собираем все уникальные ссылки на матчи
    anchors = page.query_selector_all("a[href^='/match/']")
    urls = []
    seen = set()
    for a in anchors:
        href = a.get_attribute("href")
        if href and href.startswith("/match/"):
            full = "https://rivalsmeta.com" + href
            if full not in seen:
                seen.add(full)
                urls.append(full)

    logging.info("Всего матчей найдено: %d", len(urls))
    return urls

def extract_match_data(page, match_url):
    logging.info("Загружаем страницу матча: %s", match_url)
    try:
        page.goto(match_url, wait_until="networkidle")
        # ждем скрипт с данными Next.js
        page.wait_for_selector("script#__NEXT_DATA__", timeout=10000)
        raw = page.query_selector("script#__NEXT_DATA__").inner_text()
        payload = json.loads(raw)
        match_data = payload.get("props", {}) \
                            .get("pageProps", {}) \
                            .get("match", None)
        return match_data
    except PlaywrightTimeoutError:
        logging.warning("Не удалось загрузить или найти данные для %s", match_url)
        return None

def main():
    os.makedirs(DATA_DIR, exist_ok=True)

    logging.info("Запускаем Playwright…")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Шаг 1: получить URL-ы всех матчей
        match_urls = load_all_match_urls(page)

        # Шаг 2: для каждого URL загрузить JSON-описание матча и сохранить
        for url in match_urls:
            # имя файла — всё после "/match/"
            filename = url.split("/match/", 1)[1] + ".json"
            filepath = os.path.join(DATA_DIR, filename)
            if os.path.exists(filepath):
                logging.info("Уже сохранено: %s, пропускаем", filename)
                continue

            match_data = extract_match_data(page, url)
            if match_data:
                with open(filepath, "w", encoding="utf-8") as f:
                    json.dump(match_data, f, ensure_ascii=False, indent=2)
                logging.info("Сохранено: %s", filepath)
            else:
                logging.warning("Нет данных для матча %s — не сохраняем", url)

        browser.close()
        logging.info("Готово, все файлы в папке %s", DATA_DIR)

if __name__ == "__main__":
    main()
