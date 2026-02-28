# detail_parser.py

import logging
from selenium.webdriver.common.by import By
from models import PlayerStats
from match_parser import BAN_RE

def parse_players(dropdown_container, summary, match_idx, hero_map):
    """
    Парсит <div class="match-dropdown">:
      - обновляет summary.banned и summary.replay_id
      - возвращает список PlayerStats (добавлен новый атрибут hero)
    """
    # баны
    bans = []
    for img in dropdown_container.find_elements(By.CSS_SELECTOR, "div.bans .ban img"):
        src = img.get_attribute("src") or ""
        m = BAN_RE.search(src)
        if m:
            bid = int(m.group(1))
            bans.append(hero_map.get(bid, str(bid)))
    summary.banned = ",".join(bans)

    # Replay ID
    try:
        summary.replay_id = dropdown_container.find_element(
            By.CSS_SELECTOR, "div.replay-id .text span"
        ).text
    except Exception:
        summary.replay_id = ""

    players = []
    # перебираем строки таблицы
    for row in dropdown_container.find_elements(By.CSS_SELECTOR, "table tr"):
        # пропускаем заголовок
        if row.find_elements(By.TAG_NAME, "th"):
            continue
        try:
            # Player
            player_name = row.find_element(
                By.CSS_SELECTOR, "td .player-info .name"
            ).text.strip()

            # Hero (первый в списке .other-heroes)
            hero_img = row.find_element(
                By.CSS_SELECTOR, "td .other-heroes .hero img"
            )
            src = hero_img.get_attribute("src") or ""
            m2 = BAN_RE.search(src)
            hero_name = hero_map.get(int(m2.group(1)), "") if m2 else ""

            # Rank
            player_rank = row.find_element(
                By.CSS_SELECTOR, "td .rank-info .name"
            ).text.strip()

            # K/D/A
            kda_text = row.find_element(By.CSS_SELECTOR, "td .kda .avg").text
            k_str, d_str, a_str = [x.strip() for x in kda_text.split("/")]
            kills, deaths, assists = int(k_str), int(d_str), int(a_str)

            # Damage
            damage = int(row.find_element(
                By.CSS_SELECTOR, "td .damage .text"
            ).text.replace(",", ""))

            # Dmg Taken
            dmg_taken = int(row.find_element(
                By.CSS_SELECTOR, "td .dmg-taken .text"
            ).text.replace(",", ""))

            # Healing
            healing = int(row.find_element(
                By.CSS_SELECTOR, "td .heal .text"
            ).text.replace(",", ""))

            # Self?
            is_self = "currentPlayer" in row.get_attribute("class")

            stats = PlayerStats(
                match_idx=match_idx,
                player=player_name,
                hero=hero_name,
                is_self=is_self,
                rank=player_rank,
                kills=kills,
                deaths=deaths,
                assists=assists,
                damage=damage,
                dmg_taken=dmg_taken,
                healing=healing
            )
            players.append(stats)
        except Exception as e:
            logging.error(f"Ошибка парсинга игрока в матче {match_idx}: {e}")

    return players
