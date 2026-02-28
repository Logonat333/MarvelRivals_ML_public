import logging
import time
import os
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
)

# Константы селекторов и значений по умолчанию
ACCEPT_BTN_SELECTOR = "button.ncmp__btn"
ACCEPT_ALL_SELECTOR = "button[onclick*=\"__npcmp('save')\"]"
SHOW_MORE_SELECTOR = "button.show-more-btn"
MATCH_SELECTOR = "div.match-details"
DEFAULT_TIMEOUT = 5  # секунд
SCROLL_PAUSE = 0.5   # секунд перед поиском следующего элемента
SHOW_MORE_TIMEOUT = 10  # тайм-аут ожидания кнопки Show More
UPDATE_BTN_XPATH = "//button[span[contains(@class, 'text') and normalize-space(text())='Update']]"
# Время ожидания после нажатия кнопки Update (2 минуты)
UPDATE_WAIT_TIME = 2 * 60


def debug_screenshot(driver: WebDriver, prefix: str) -> None:
    """Сохраняет скриншот для дебага при возникновении проблем с кнопкой Show More."""
    ts = int(time.time() * 1000)
    folder = "debug_screens"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{prefix}_{ts}.png")
    driver.save_screenshot(path)
    logging.debug("Скриншот сохранён: %s", path)


def safe_click(driver: WebDriver, element) -> None:
    """
    Пытается кликнуть по элементу обычным способом,
    при перехвате клика — через JavaScript.
    """
    driver.execute_script("arguments[0].scrollIntoView(true);", element)
    try:
        element.click()
    except ElementClickInterceptedException:
        logging.debug("Перехват клика, используем JS для клика")
        driver.execute_script("arguments[0].click();", element)


def load_more_matches(source: WebDriver, manual_click: bool = False, timeout: int = DEFAULT_TIMEOUT):
    """
    Загружает все матчи, нажимая кнопки на странице:
      1. Если manual_click=True, просит пользователя подтвердить, что
         он нажал «Load More» самостоятельно.
      2. Нажимает «Accept» и «Accept All» (если есть).
      3. Нажимает «Show More» в цикле, пока кнопка не исчезнет.
    Возвращает список текстов всех блоков матчей.
    """
    if not isinstance(source, WebDriver):
        logging.info("Источник для пагинации не является WebDriver")
        return []

    driver = source

    # 1) Ручной ввод для Load More
    if manual_click:
        resp = input(
            "После нажатия кнопки 'Load More', введите 'yes' и нажмите Enter: "
        ).strip().lower()
        if resp == "yes":
            logging.info("Пользователь подтвердил загрузку всех матчей.")
        else:
            logging.warning(
                "Подтверждение не получено, продолжаем без дополнительной загрузки."
            )
        elements = driver.find_elements(By.CSS_SELECTOR, MATCH_SELECTOR)
        return [el.text for el in elements]

    # 2) Обработка Accept и Accept All
    try:
        logging.debug("Ожидаем кнопку Accept…")
        accept_btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ACCEPT_BTN_SELECTOR))
        )
        safe_click(driver, accept_btn)
        logging.info("Кнопка Accept нажата")

        # Ждём исчезновения баннера
        try:
            WebDriverWait(driver, timeout).until(EC.staleness_of(accept_btn))
        except TimeoutException:
            time.sleep(SCROLL_PAUSE)

        # Пауза перед Accept All
        time.sleep(SCROLL_PAUSE)

        try:
            logging.debug("Ожидаем кнопку Accept All…")
            accept_all = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ACCEPT_ALL_SELECTOR))
            )
            safe_click(driver, accept_all)
            logging.info("Кнопка Accept All нажата")
        except TimeoutException:
            logging.info("Кнопка Accept All не найдена")
    except TimeoutException:
        logging.info("Кнопка Accept не найдена")

    # 3) Попытка нажать кнопку Update
    try:
        logging.debug("Ожидаем кнопку Update…")
        update_btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH, UPDATE_BTN_XPATH))
        )
        safe_click(driver, update_btn)
        logging.info("Кнопка Update нажата, ожидание %d секунд", UPDATE_WAIT_TIME)
        time.sleep(UPDATE_WAIT_TIME)
        logging.info("Ожидание завершено, обновляем страницу")
        driver.refresh()
        logging.info("Страница обновлена")

        try:
            WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, "matchmode"))
            )
            select = Select(driver.find_element(By.ID, "matchmode"))
            select.select_by_value("2")
            value = select.first_selected_option.get_attribute("value")
            if value == "2":
                logging.info("Фильтр Competitive установлен")
            else:
                logging.warning(
                    f"Не удалось установить фильтр Competitive (value={value})"
                )
        except TimeoutException:
            logging.warning(
                "Не удалось установить фильтр Competitive после обновления"
            )
    except TimeoutException:
        logging.info("Кнопка Update не найдена")

    # 4) Цикл нажатия Show More
    prev_count = len(driver.find_elements(By.CSS_SELECTOR, MATCH_SELECTOR))
    logging.info("Начальное количество матчей: %d", prev_count)

    while True:
        try:
            logging.debug("Ищем кнопку 'Show More'…")
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(SCROLL_PAUSE)

            buttons = driver.find_elements(By.CSS_SELECTOR, SHOW_MORE_SELECTOR)
            logging.debug("Найдено кнопок Show More: %d", len(buttons))
            if not buttons:
                logging.info("Кнопка Show More не найдена")
                debug_screenshot(driver, "no_show_more")
                break

            show_more = buttons[-1]
            logging.debug("Пытаемся нажать кнопку Show More #%d", len(buttons))
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});",
                show_more,
            )

            try:
                WebDriverWait(driver, SHOW_MORE_TIMEOUT).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, SHOW_MORE_SELECTOR))
                )
            except TimeoutException:
                logging.info("Кнопка Show More не стала кликабельной")
                debug_screenshot(driver, "not_clickable")
                break

            safe_click(driver, show_more)
            WebDriverWait(driver, timeout).until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, MATCH_SELECTOR)) > prev_count
            )
            prev_count = len(driver.find_elements(By.CSS_SELECTOR, MATCH_SELECTOR))
            logging.info("Загружено матчей: %d", prev_count)
        except TimeoutException:
            logging.info("Дополнительных матчей нет")
            break
        except Exception as e:
            logging.warning("Ошибка при клике Show More: %s", e)
            debug_screenshot(driver, "show_more_error")
            break

    # 5) Сбор и возврат текстов всех матчей
    elements = driver.find_elements(By.CSS_SELECTOR, MATCH_SELECTOR)
    return [el.text for el in elements]
