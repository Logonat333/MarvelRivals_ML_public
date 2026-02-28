import os

def generate_report(
    output_dir,
    cls_res, reg_res, anomaly_count, causal_dict, synergy_results,
    std_bans_df, ban_eff_df, targ_bans_df,
    rec_list, counter_df, resource_gap_df
):
    """
    Генерирует Markdown-отчёт со всеми анализами:
    - Классификация
    - Регрессия
    - Обнаружение аномалий
    - Каузальный анализ
    - Синергия героев
    - Анализ банов
    - Рекомендательная система
    - Контр-пики
    - Дефицит ресурсов
    """
    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, "report.md")

    lines = []
    # Заголовок
    lines.append("# Краткий отчёт по анализу матчей")
    lines.append("")  # пустая строка

    # Краткие рекомендации
    lines.append("## Краткие рекомендации")
    lines.append("")  # пустая строка

    # 1. Каузальный эффект героев
    if causal_dict:
        lines.append("- Каузальный эффект героев")
        # топ-4 по ATE
        top_causal = sorted(causal_dict.items(), key=lambda x: x[1], reverse=True)[:4]
        for hero, ate in top_causal:
            lines.append(f"- **{hero}** (ATE {ate:+.2f})")
        lines.append("")  # разделитель

    # 2. Сильные пары героев
    pair_df = synergy_results.get("pairs")
    if pair_df is not None and not pair_df.empty:
        lines.append("- Сильные пары героев")
        filt = pair_df[pair_df["total_matches"] >= 30]
        top_pairs = (
            filt.sort_values(["win_rate", "total_matches"], ascending=[False, False])
            .head(3)
        )
        for _, row in top_pairs.iterrows():
            heroes = f"{row['hero1']} + {row['hero2']}"
            lines.append(
                f"- **{heroes}** — {row['win_rate']*100:.1f}% побед, {int(row['total_matches'])} матчей"
            )
        lines.append("")

    # 3. Лучшие баны по эффекту
    if ban_eff_df is not None and not ban_eff_df.empty:
        lines.append("- Лучшие баны по эффекту")
        top_bans = ban_eff_df.sort_values("effect", ascending=False).head(4)
        for _, row in top_bans.iterrows():
            lines.append(
                f"- **{row['hero']}** — эффект {row['effect']*100:.1f}%"
            )
        lines.append("")

    # 4. Топ-рекомендации героев
    if rec_list:
        top_recs = ", ".join(rec_list[:5])
        lines.append(f"- Топ-рекомендации героев: {top_recs}")
        lines.append("")

    # 5. Сложные противники (контр-пики)
    if counter_df is not None and not counter_df.empty:
        lines.append("- Сложные противники (контр-пики)")
        top_counters = counter_df.sort_values("effect").head(5)
        for _, row in top_counters.iterrows():
            lines.append(
                f"- **{row['opp_hero']}** против **{row['self_hero']}** — эффект {row['effect']*100:.1f}%"
            )
        lines.append("")

    # 6. Наибольший дефицит ресурсов
    if resource_gap_df is not None and not resource_gap_df.empty:
        lines.append("- Наибольший дефицит ресурсов")
        top_gaps = resource_gap_df.head(5)
        for _, rg in top_gaps.iterrows():
            lines.append(
                f"- **{rg['hero']}**: ΔDamage {rg['damage_diff']:+.0f}"
            )
        lines.append("")

    # Собираем и сохраняем отчёт
    content = "\n".join(lines)
    content += "\n---\n\n"
    content += "Все артефакты и детальные отчёты сохранены в той же папке."

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"[Report] Отчёт сохранён: {report_path}")
