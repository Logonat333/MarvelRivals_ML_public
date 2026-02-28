# match_parser.py

import re
import logging
from selenium.webdriver.common.by import By
from helpers import parse_relative_time, parse_duration
from models import MatchSummary

# Регэксп для банов (будет передан в detail_parser)
BAN_RE = re.compile(r"img_selecthero_(\d+)001")

def parse_match(container, hero_map: dict, match_idx: int):
    """
    Парсит сводные данные матча. 
    Возвращает (MatchSummary, arrow_element).
    """
    anchor = container.find_element(By.CSS_SELECTOR, "a.match")
    result = "WIN" if "win" in anchor.get_attribute("class") else "LOSS"

    date_txt = container.find_element(
        By.CSS_SELECTOR, ".hero .wrapper .date"
    ).text
    played_at = parse_relative_time(date_txt)

    hero = container.find_element(
        By.CSS_SELECTOR, ".hero .wrapper .name"
    ).text

    dur_txt = container.find_element(
        By.CSS_SELECTOR, ".hero .wrapper .duration span:nth-child(2)"
    ).text
    duration_s = parse_duration(dur_txt)

    kda_txt = container.find_element(
        By.CSS_SELECTOR, ".kda .avg"
    ).text
    k, d, a = [int(x.strip()) for x in kda_txt.split("/")]

    rank = container.find_element(
        By.CSS_SELECTOR, ".stats .rank-info .name"
    ).text

    pts_txt = container.find_element(
        By.CSS_SELECTOR, ".stats .rank-add-score span"
    ).text
    points = pts_txt.strip("()")

    map_name = container.find_element(
        By.CSS_SELECTOR, "div.map .name"
    ).text

    sp = container.find_elements(
        By.CSS_SELECTOR, "div.map .score span"
    )
    score = f"{sp[0].text}:{sp[1].text}"

    # стрелочка для открытия деталей
    arrow = container.find_element(By.CSS_SELECTOR, "a.match .link-ind")

    summary = MatchSummary(
        match_idx=match_idx,
        result=result,
        played_at=played_at,
        hero=hero,
        duration_s=duration_s,
        kills=k,
        deaths=d,
        assists=a,
        rank=rank,
        points=points,
        map=map_name,
        score=score,
        banned="",      # заполним в detail_parser
        replay_id="",   # тоже в detail_parser
    )
    logging.info(f"Матч #{match_idx} parsed: {result}, {hero}")
    return summary, arrow
