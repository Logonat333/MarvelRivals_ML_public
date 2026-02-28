# modules/causal_analysis.py

import os
import pandas as pd
from dowhy import CausalModel
from utils.features import build_match_features

def run(matches_df, players_df=None, history_df=None, output_dir=None):
    """
    Выполняет каузальный анализ для топ-10 героев.
    Сохраняет все файлы в поддиректорию 'causal' внутри output_dir.
    """
    if output_dir is None:
        raise ValueError("Не указан output_dir для сохранения результатов каузального анализа")

    # Папка для артефактов каузального анализа
    causal_dir = os.path.join(output_dir, "causal")
    os.makedirs(causal_dir, exist_ok=True)

    # Топ-10 самых часто выбираемых героев
    top10 = matches_df['hero'].value_counts().nlargest(10).index.tolist()

    # Подготовка датафрейма с фичами и таргетом
    X, y = build_match_features(matches_df)
    df = pd.concat([X, y.rename('outcome')], axis=1)
    common_causes = ['duration_s', 'rank_num']

    results = {}

    for hero in top10:
        treatment_col = f"hero_{hero}"
        if treatment_col not in df.columns:
            continue

        model = CausalModel(
            data=df,
            treatment=treatment_col,
            outcome='outcome',
            common_causes=common_causes
        )
        identified = model.identify_effect()
        estimate = model.estimate_effect(
            identified,
            method_name="backdoor.propensity_score_matching"
        )
        ate = float(estimate.value)
        results[hero] = ate



    # Сохраняем сводную таблицу
    summary_df = pd.DataFrame([
        {'hero': h, 'ate': a}
        for h, a in results.items()
    ]).sort_values('ate', ascending=False)
    summary_path = os.path.join(causal_dir, "causal_summary.csv")
    summary_df.to_csv(summary_path, index=False, encoding='utf-8-sig')

    print(f"[Causal] Итоговая таблица ATE: {summary_path}")

    return results
