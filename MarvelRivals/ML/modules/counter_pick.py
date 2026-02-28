# modules/counter_pick.py

import os
import pandas as pd

def run(matches_df, players_df, history_df=None, output_dir=None):
    """
    Анализ контр-пиков:
      - Для каждого вашего героя (is_self=True) и каждого вражеского героя (is_self=False)
        вычисляет разницу в вашей win_rate при встрече с этим героем относительно среднего.
      - Сортировка по наименьшей разнице → сильнейшие контр-пики.
    Возвращает DataFrame counter_df с колонками:
      ['self_hero', 'opp_hero', 'n_matches', 'wins', 'win_rate', 'baseline', 'effect']
    """

    # 1. соединяем результат матча для каждого игрока
    df = players_df.merge(
        matches_df[['match_idx', 'result']],
        on='match_idx', how='left'
    )
    df['win'] = (df['result'].str.upper() == 'WIN').astype(int)

    # 2. выделяем только ваши игры
    you = df[df['is_self'] == True][['match_idx', 'hero', 'win']].rename(
        columns={'hero':'self_hero', 'win':'self_win'}
    )

    # 3. считаем базовый win_rate для каждого self_hero
    baseline = you.groupby('self_hero')['self_win'] \
                  .agg(['count','mean']) \
                  .rename(columns={'count':'total_games','mean':'baseline'}) \
                  .reset_index()

    # 4. выделяем противников
    opp = df[df['is_self'] == False][['match_idx', 'hero']].rename(
        columns={'hero':'opp_hero'}
    )

    # 5. объединяем по match_idx → пары (self_hero, opp_hero)
    merged = you.merge(opp, on='match_idx', how='inner')

    # 6. группируем и считаем статистику
    stats = merged.groupby(['self_hero','opp_hero']) \
                  .agg(n_matches=('self_win','count'),
                       wins=('self_win','sum')) \
                  .reset_index()
    # убираем редкие пары
    stats = stats[stats['n_matches'] >= 5]

    # 7. объединяем с baseline и считаем effect
    counter_df = stats.merge(baseline[['self_hero','baseline']], on='self_hero')
    counter_df['win_rate'] = counter_df['wins'] / counter_df['n_matches']
    counter_df['effect']   = counter_df['win_rate'] - counter_df['baseline']

    # 8. сортировка: для каждого self_hero по наименьшему effect
    groups = []
    for hero, grp in counter_df.groupby('self_hero'):
        top5 = grp.sort_values('effect').head(5)
        groups.append(top5)
    counter_df = pd.concat(groups, ignore_index=True)

    # 9. сохраняем полный CSV
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, 'counter_picks.csv')
        counter_df.to_csv(path, index=False, encoding='utf-8-sig')
        print(f"[CounterPick] Сохранён полный список контр-пиков: {path}")

    return counter_df
