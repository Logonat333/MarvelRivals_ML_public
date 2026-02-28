# modules/resource_gap.py

import os
import pandas as pd

def run(matches_df, players_df, history_df=None, output_dir=None):
    """
    Анализ дефицита ресурсов:
      - Для каждого вашего героя (is_self=True) вычисляет разницу
        между текущими значениями damage, healing, dmg_taken и
        их средним по всем матчам на этом герое.
      - Усредняет только отрицательные отклонения (дефицит).
    Возвращает DataFrame с колонками:
      ['hero', 'damage_diff', 'healing_diff', 'dmg_taken_diff'].
    """
    you = players_df[players_df['is_self'] == True]

    # Средние показатели по герою
    mean_stats = you.groupby('hero').agg({
        'damage': 'mean',
        'healing': 'mean',
        'dmg_taken': 'mean'
    }).rename(columns={
        'damage': 'mean_damage',
        'healing': 'mean_healing',
        'dmg_taken': 'mean_dmg_taken'
    }).reset_index()

    # Разница текущего матча и среднего
    merged = you.merge(mean_stats, on='hero', how='left')
    merged['damage_diff']    = merged['damage']    - merged['mean_damage']
    merged['healing_diff']   = merged['healing']   - merged['mean_healing']
    merged['dmg_taken_diff'] = merged['dmg_taken'] - merged['mean_dmg_taken']

    # Усредняем только отрицательные отклонения
    agg = merged.groupby('hero').agg({
        'damage_diff':    lambda x: x[x < 0].mean(),
        'healing_diff':   lambda x: x[x < 0].mean(),
        'dmg_taken_diff': lambda x: x[x < 0].mean()
    }).reset_index().fillna(0)

    resource_gap_df = agg.sort_values('damage_diff')

    # Сохраняем полный CSV
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, 'resource_gap_summary.csv')
        resource_gap_df.to_csv(path, index=False, encoding='utf-8-sig')
        print(f"[ResourceGap] Сохранён отчёт по дефициту ресурсов: {path}")

    return resource_gap_df
