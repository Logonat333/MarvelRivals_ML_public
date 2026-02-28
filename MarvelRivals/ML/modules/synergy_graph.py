# modules/synergy_graph.py

import os
import pandas as pd
import itertools
from utils.features import label_periods

def run(matches_df, players_df, history_df=None, output_dir=None):
    """
    Анализ синергии групп героев:
      - Для групп размера 2–6 героев вычисляет total_matches, wins и win_rate.
      - Сохраняет полные CSV в поддиректорию 'hero_synergy' внутри output_dir.
      - Возвращает топ-N для каждой группы, отфильтрованное по total_matches (убывание).
    """
    if output_dir is None:
        raise ValueError("Не указан output_dir для сохранения таблиц синергии")
    hero_dir = os.path.join(output_dir, "hero_synergy")
    os.makedirs(hero_dir, exist_ok=True)

    # Если есть история, размечаем периоды
    if history_df is not None:
        matches_df = label_periods(matches_df, history_df)

    # Индексы выигранных матчей
    win_idx = set(matches_df.loc[matches_df['result'].str.upper() == 'WIN', 'match_idx'])

    # Герои, участвовавшие в каждом матче
    heroes_by_match = (
        players_df.groupby('match_idx')['hero']
        .apply(lambda s: sorted(set(s)))
        .to_dict()
    )

    # Подсчёт total_matches и wins
    totals = {k: {} for k in range(2, 7)}
    wins   = {k: {} for k in range(2, 7)}

    for mid, heroes in heroes_by_match.items():
        for k in totals:
            for combo in itertools.combinations(heroes, k):
                totals[k][combo] = totals[k].get(combo, 0) + 1
                if mid in win_idx:
                    wins[k][combo] = wins[k].get(combo, 0) + 1

    # Лимиты для топ-N
    settings = {2: 80, 3: 80, 4: 40, 5: 40, 6: 40}
    names    = {2: 'pairs', 3: 'triplets', 4: 'quads', 5: 'quints', 6: 'sextets'}
    results  = {}

    for k, top_n in settings.items():
        # Собираем данные в DataFrame
        rows = []
        for combo, tot in totals[k].items():
            w = wins[k].get(combo, 0)
            rows.append({
                **{f'hero{i+1}': combo[i] for i in range(k)},
                'total_matches': tot,
                'wins': w,
                'win_rate': w / tot if tot > 0 else 0
            })
        df = pd.DataFrame(rows)

        # Сохраняем полную таблицу, сортируя по total_matches, затем win_rate
        full_df = df.sort_values(['total_matches', 'win_rate'], ascending=[False, False])
        path = os.path.join(hero_dir, f"{names[k]}.csv")
        full_df.to_csv(path, index=False, encoding='utf-8-sig')
        print(f"[Synergy] Полная таблица синергии ({names[k]}) сохранена: {path}")

        # Отбираем топ-N по total_matches
        results[names[k]] = full_df.head(top_n)

    return results
