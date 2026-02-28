import logging
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, UnexpectedAlertPresentException

from config import CHROMEDRIVER_PATH
from match_parser import parse_match
from detail_parser import parse_players
from pagination import load_more_matches, safe_click

BASE_URL = "https://rivalsmeta.com"

class RivalMetaScraper:
    def __init__(self):
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s"
        )
        service = Service(CHROMEDRIVER_PATH)
        options = webdriver.ChromeOptions()
        self.driver = webdriver.Chrome(service=service, options=options)
        self.wait = WebDriverWait(self.driver, 20)

    def _dismiss_alert(self):
        """Закрывает текущее всплывающее окно alert, если оно есть."""
        try:
            alert = self.driver.switch_to.alert
            text = alert.text
            alert.accept()
            logging.debug("Закрыто всплывающее окно: %s", text)
        except Exception:
            pass

    def _close_banners(self):
        """Закрывает всплывающие окна Accept/Accept All на сайте."""
        try:
            accept_btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ncmp__btn"))
            )
            safe_click(self.driver, accept_btn)
            try:
                WebDriverWait(self.driver, 5).until(EC.staleness_of(accept_btn))
            except TimeoutException:
                time.sleep(0.5)

            time.sleep(0.5)
            try:
                accept_all = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "button[onclick*=\"__npcmp('save')\"]"))
                )
                safe_click(self.driver, accept_all)
                self._dismiss_alert()
            except TimeoutException:
                logging.debug("Кнопка Accept All не найдена")
        except TimeoutException:
            logging.debug("Баннер Accept не найден")

    def find_player_url(self, name: str) -> str:
        """Возвращает ссылку на профиль игрока по его нику."""
        logging.info("Ищем игрока %s", name)
        self.driver.get(BASE_URL)
        self._close_banners()
        try:
            inp = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.search input"))
            )
            inp.clear()
            inp.send_keys(name)
            self.driver.find_element(By.CSS_SELECTOR, "div.search button").click()
            self._dismiss_alert()
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.players")))

            for a in self.driver.find_elements(By.CSS_SELECTOR, "div.players a.player"):
                text = a.find_element(By.CSS_SELECTOR, "div.name").text.strip()
                if text.lower() == name.lower():
                    href = a.get_attribute("href")
                    if not href.startswith("http"):
                        href = BASE_URL + href
                    logging.info("Найден профиль %s", href)
                    return href
        except TimeoutException:
            logging.error("Поиск игрока завершился тайм-аутом")
        except UnexpectedAlertPresentException:
            self._dismiss_alert()
            logging.error("Поиск прерван из-за всплывающего окна")

        raise ValueError("Игрок не найден")

    def open(self, url: str):
        logging.debug("Переходим по адресу: %s", url)
        self.driver.get(url)
        logging.info("Открыта страница %s", url)
        try:
            logging.debug("Ожидаем элемент фильтра Competitive")
            self.wait.until(EC.element_to_be_clickable((By.ID, "matchmode")))
            select = Select(self.driver.find_element(By.ID, "matchmode"))
            select.select_by_value("2")
            logging.debug("Фильтр Competitive выбран")
            value = select.first_selected_option.get_attribute("value")
            if value == "2":
                logging.info("Фильтр Competitive установлен")
            else:
                logging.warning(
                    f"Не удалось установить фильтр Competitive (value={value})"
                )
        except TimeoutException:
            logging.warning(
                "Не удалось найти элемент фильтра Competitive — продолжаем"
            )

    def scrape_matches(self):
        # 1) подгружаем все матчи автоматически
        load_more_matches(self.driver)

        # 2) строим карту героям для банов
        hero_map = {
            int(opt.get_attribute("value")): opt.text.strip()
            for opt in Select(self.driver.find_element(By.ID, "hero_id")).options
            if opt.get_attribute("value") != "0"
        }
        logging.debug("Построена карта героев из %d записей", len(hero_map))

        matches = []
        players = []
        match_idx = 0

        containers = self.driver.find_elements(By.CSS_SELECTOR, "div.match-details")
        logging.info(f"Всего матчей для парсинга: {len(containers)}")

        for cont in containers:
            match_idx += 1
            logging.debug("Парсим матч #%d", match_idx)
            try:
                summary, arrow = parse_match(cont, hero_map, match_idx)
                matches.append(summary)

                self.driver.execute_script("arguments[0].scrollIntoView(true);", arrow)
                self.driver.execute_script("arguments[0].click();", arrow)
                self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.match-dropdown")))

                dropdown = cont.find_element(By.CSS_SELECTOR, "div.match-dropdown")
                new_players = parse_players(dropdown, summary, match_idx, hero_map)
                players.extend(new_players)
                logging.info("- данные об играх получены")

                time.sleep(0.2)
                self.driver.execute_script("arguments[0].click();", arrow)

            except Exception as e:
                logging.error(f"Ошибка в матче #{match_idx}: {e}")

        return matches, players

    def close(self):
        logging.debug("Закрываем браузер")
        self.driver.quit()
