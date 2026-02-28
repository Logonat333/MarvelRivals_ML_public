# utils/features.py

import pandas as pd
import numpy as np
import networkx as nx

# Для рангов: базовый уровень + подуровень
RANK_BASE = {
    'Bronze': 1,
    'Silver': 2,
    'Gold': 3,
    'Platinum': 4,
    'Diamond': 5,
    'Immortal': 6
}

def encode_rank(rank_str: str) -> int:
    """
    Преобразует строку вида 'Platinum 2' в числовое значение.
    Например, 'Platinum 2' -> 4*10 + 2 = 42
    """
    try:
        base, tier = rank_str.split()
        return RANK_BASE.get(base, 0) * 10 + int(tier)
    except:
        return 0

def build_match_features(matches_df: pd.DataFrame) -> (pd.DataFrame, pd.Series):
    """
    Строит признаки и целевую метку для классификации исхода матча.
    Возвращает X (features) и y (outcome).
    """
    df = matches_df.copy()
    # Целевая метка: Win=1, иначе 0
    df['outcome'] = (df['result'].str.upper() == 'WIN').astype(int)

    # Кодируем ранг
    df['rank_num'] = df['rank'].apply(encode_rank)

    # One-hot кодирование карты и героя
    df = pd.concat([
        df,
        pd.get_dummies(df['map'], prefix='map'),
        pd.get_dummies(df['hero'], prefix='hero'),
    ], axis=1)

    feature_cols = ['duration_s', 'kills', 'deaths', 'assists', 'rank_num']
    feature_cols += [c for c in df.columns if c.startswith('map_') or c.startswith('hero_')]

    X = df[feature_cols]
    y = df['outcome']
    return X, y

def build_player_features(matches_df: pd.DataFrame, players_df: pd.DataFrame) -> (pd.DataFrame, pd.DataFrame):
    """
    Строит признаки и таргеты для регрессии kills/deaths/assists по игрокам.
    Возвращает X (features) и y (DataFrame с колонками kills, deaths, assists).
    """
    df = players_df.copy()

    # Кодируем ранг
    df['rank_num'] = df['rank'].apply(encode_rank)

    # Логарифмируем численные метрики
    df['damage_log'] = np.log1p(df['damage'])
    df['dmg_taken_log'] = np.log1p(df['dmg_taken'])
    df['healing_log'] = np.log1p(df['healing'])

    # One-hot кодирование героя
    df = pd.concat([df, pd.get_dummies(df['hero'], prefix='hero')], axis=1)

    feature_cols = ['rank_num', 'damage_log', 'dmg_taken_log', 'healing_log']
    feature_cols += [c for c in df.columns if c.startswith('hero_')]

    X = df[feature_cols]
    y = df[['kills', 'deaths', 'assists']]
    return X, y

def build_hero_graph(players_df: pd.DataFrame) -> nx.Graph:
    """
    Строит неориентированный граф синергии героев на основе совместных матчей.
    Узлы — герои, рёбра взвешены количеством совместных игр.
    """
    G = nx.Graph()
    for match_id, grp in players_df.groupby('match_idx'):
        heroes = grp['hero'].tolist()
        for i in range(len(heroes)):
            for j in range(i + 1, len(heroes)):
                u, v = heroes[i], heroes[j]
                if G.has_edge(u, v):
                    G[u][v]['weight'] += 1
                else:
                    G.add_edge(u, v, weight=1)
    return G

def label_periods(df: pd.DataFrame, history_df: pd.DataFrame) -> pd.DataFrame:
    """
    Добавляет колонку period_comment ('comment' из history_df) по дате played_at.
    Все матчи до первой даты — 'before', затем по сегментам.
    """
    df = df.copy()
    df['played_at'] = pd.to_datetime(df['played_at'])
    df['period_comment'] = 'before'
    history_sorted = history_df.sort_values('data')
    for _, row in history_sorted.iterrows():
        mask = df['played_at'] >= row['data']
        df.loc[mask, 'period_comment'] = row['comment']
    return df
