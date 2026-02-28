# modules/classification.py

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from utils.features import build_match_features, label_periods

def run(matches_df, history_df=None, output_dir=None):
    """
    Прогноз исхода матча (классификация).
    Вычисляет среднюю AUC по 5-кратной перекрёстной проверке и возвращает словарь с результатами.
    Графики не строятся и не сохраняются.
    """
    df = matches_df.copy()
    if history_df is not None:
        df = label_periods(df, history_df)

    X, y = build_match_features(df)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    aucs = cross_val_score(
        RandomForestClassifier(n_estimators=100, random_state=42),
        X, y, cv=cv, scoring='roc_auc'
    )
    auc_mean, auc_std = aucs.mean(), aucs.std()
    print(f"[Classification] AUC CV: {auc_mean:.3f} ± {auc_std:.3f}")

    return {
        'auc_mean': auc_mean,
        'auc_std': auc_std
    }
