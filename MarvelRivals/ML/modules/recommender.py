# modules/recommender.py

import os
import pandas as pd
from sklearn.decomposition import TruncatedSVD

def run(matches_df, players_df, history_df=None, output_dir=None):
    """
    Обучает SVD-рекомендатель на основе выигрышей игроков на разных героях.
    Возвращает список топ-10 рекомендуемых героев и сохраняет recommendations.csv.
    """
    # 1. Объединяем таблицы, чтобы получить исход матча для каждого игрока
    df = players_df.merge(
        matches_df[['match_idx', 'result']],
        on='match_idx', how='left'
    )
    df['win'] = (df['result'].str.upper() == 'WIN').astype(int)

    # 2. Строим матрицу игрок×герой с рейтингом = доля побед
    stats = df.groupby(['player', 'hero']).agg(
        n_matches=('win', 'count'),
        n_wins=('win', 'sum')
    ).reset_index()
    stats['win_rate'] = stats['n_wins'] / stats['n_matches']
    rating_matrix = stats.pivot(index='player', columns='hero', values='win_rate').fillna(0)

    # 3. SVD-декомпозиция
    svd = TruncatedSVD(n_components=10, random_state=42)
    user_factors = svd.fit_transform(rating_matrix)         # (n_users, 10)
    item_factors = svd.components_.T                       # (n_items, 10)

    # 4. Восстанавливаем приблизительный рейтинг
    predicted = pd.DataFrame(
        user_factors.dot(item_factors.T),
        index=rating_matrix.index,
        columns=rating_matrix.columns
    )

    # 5. Идентифицируем нашего пользователя
    self_players = players_df.loc[players_df['is_self'] == True, 'player'].unique()
    if len(self_players) == 0:
        raise ValueError("Не найдены строки с is_self=True в players_df")
    user_id = self_players[0]

    # 6. Получаем рекомендации: топ-10 героев с наивысшим предсказанным win_rate
    #    среди тех, которыми пользователь еще играл или не играл
    recs = predicted.loc[user_id].sort_values(ascending=False).head(10)
    recommendations = recs.index.tolist()

    # 7. Сохраняем в CSV
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        rec_df = recs.reset_index()
        rec_df.columns = ['hero', 'predicted_win_rate']
        path = os.path.join(output_dir, "recommendations.csv")
        rec_df.to_csv(path, index=False, encoding='utf-8-sig')
        print(f"[Recommender] Рекомендации сохранены: {path}")

    print("[Recommender] Топ-10 рекомендуемых героев:", recommendations)
    return recommendations
