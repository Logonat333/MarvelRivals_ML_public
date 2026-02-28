# modules/anomaly.py

import os
from sklearn.ensemble import IsolationForest
from utils.features import build_match_features

def run(matches_df, history_df=None, output_dir=None):
    """
    Обнаружение аномалий. Сохраняет в CSV только аномальные матчи с пояснениями:
    добавляется колонка 'anomaly_score' — чем ниже значение, тем сильнее аномалия.
    """
    if output_dir is None:
        raise ValueError("Не указан output_dir для сохранения результатов аномалий")

    # 1. Строим признаки для модели
    X, _ = build_match_features(matches_df)

    # 2. Обучаем Isolation Forest и получаем метки и оценки
    iso = IsolationForest(contamination=0.05, random_state=42)
    preds = iso.fit_predict(X)
    scores = iso.decision_function(X)  # чем ниже, тем сильнее аномалия

    # 3. Добавляем в DataFrame признаки аномалий
    df = matches_df.copy()
    df['anomaly'] = (preds == -1)
    df['anomaly_score'] = scores

    # 4. Оставляем только аномальные матчи
    anomalies = df[df['anomaly']].copy()
    anomalies = anomalies.sort_values('anomaly_score')  # сначала самые аномальные

    # 5. Сохраняем в CSV
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "anomalies_only.csv")
    anomalies.to_csv(path, index=False, encoding='utf-8-sig')
    count = len(anomalies)

    print(f"[Anomaly] Сохранены только аномальные матчи с пояснением: {path} (найдено {count})")
    return count
