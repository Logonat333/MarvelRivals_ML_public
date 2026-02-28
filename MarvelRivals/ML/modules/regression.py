# modules/regression.py

from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import KFold, cross_val_score
from utils.features import build_player_features

def run(matches_df, players_df, history_df=None, output_dir=None):
    """
    Регрессия ключевых метрик.
    Модели не сохраняем, только выводим MAE.
    """
    X, y = build_player_features(matches_df, players_df)
    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    mae_k = -cross_val_score(
        GradientBoostingRegressor(random_state=42),
        X, y['kills'], cv=cv, scoring='neg_mean_absolute_error'
    ).mean()
    mae_d = -cross_val_score(
        GradientBoostingRegressor(random_state=42),
        X, y['deaths'], cv=cv, scoring='neg_mean_absolute_error'
    ).mean()
    mae_a = -cross_val_score(
        GradientBoostingRegressor(random_state=42),
        X, y['assists'], cv=cv, scoring='neg_mean_absolute_error'
    ).mean()

    print(f"[Regression] MAE: kills={mae_k:.3f}, deaths={mae_d:.3f}, assists={mae_a:.3f}")

    # Тренировка на всех данных без сохранения
    _ = GradientBoostingRegressor(random_state=42).fit(X, y['kills'])
    _ = GradientBoostingRegressor(random_state=42).fit(X, y['deaths'])
    _ = GradientBoostingRegressor(random_state=42).fit(X, y['assists'])

    return {
        'mae_kills': mae_k,
        'mae_deaths': mae_d,
        'mae_assists': mae_a
    }
