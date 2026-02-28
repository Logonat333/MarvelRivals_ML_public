import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import shap

from sklearn.ensemble import RandomForestClassifier
from utils.features import build_match_features, label_periods

def run(matches_df, history_df=None, output_dir=None, top_n=10):
    """
    Строит SHAP-анализ для модели классификации и сохраняет bar-plot
    с топ-N признаками по их влиянию на вероятность победы.

    Параметры:
        matches_df   -- DataFrame с матчами
        history_df   -- DataFrame с историей (для label_periods), необязательно
        output_dir   -- папка для сохранения артефактов; обязательна
        top_n        -- число отображаемых признаков (по важности)
    """
    if output_dir is None:
        raise ValueError("Не указан output_dir для сохранения артефактов explainable")

    # Подготовка данных
    df = matches_df.copy()
    if history_df is not None:
        df = label_periods(df, history_df)
    X, y = build_match_features(df)

    # Обучение модели на всех данных
    model = RandomForestClassifier(n_estimators=200, random_state=42)
    model.fit(X, y)

    # Вычисление SHAP-значений
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)
    # Для двоичной классификации берём вклад класса "1" (победа)
    if isinstance(shap_values, list) and len(shap_values) > 1:
        values = shap_values[1]
    else:
        values = shap_values

    # Расчёт среднего абсолютного SHAP для каждого признака
    shap_abs = np.abs(values)
    mean_shap = np.mean(shap_abs, axis=0)
    feature_imp = pd.Series(mean_shap, index=X.columns)

    # Сортировка и выбор топ-N
    top_features = feature_imp.sort_values(ascending=False).head(top_n)
    # Для горизонтального bar-chart инвертируем порядок
    top_features = top_features[::-1]

    # Создание графика
    os.makedirs(output_dir, exist_ok=True)
    plot_path = os.path.join(output_dir, "shap_summary.png")

    plt.figure(figsize=(10, 6))
    plt.barh(top_features.index, top_features.values)
    plt.xlabel("Влияние на вероятность победы (среднее |SHAP|)", fontsize=14)
    plt.ylabel("Признак", fontsize=14)
    plt.title(f"Топ {top_n} факторов, влияющих на победу", fontsize=16)
    plt.xticks(fontsize=12)
    plt.yticks(fontsize=12)
    plt.tight_layout()
    plt.savefig(plot_path, dpi=300)
    plt.close()

    print(f"[Explainable] SHAP bar-plot сохранён: {plot_path}")
