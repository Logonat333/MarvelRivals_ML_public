# modules/ban_analysis.py

import os
import pandas as pd

def run(matches_df, players_df, history_df=None, output_dir=None):
    """
    Анализ банов:
      1. Стандартные баны — топ-10 героев по частоте бана.
      2. Эффект бана — как бан героя влияет на шанс победы других.
      3. Таргетированные баны — какие герои чаще всего банят в паре с конкретными.
    Возвращает три DataFrame: std_bans_df, ban_eff_df, targ_bans_df.
    """

    # 1. Стандартные баны
    # matches_df.banned хранит строку вида "Iron Man,Spider Man,..."
    bans = matches_df['banned'].dropna().str.split(',', expand=True).stack()
    std = bans.value_counts().rename_axis('hero').reset_index(name='ban_count')
    std['ban_rate'] = std['ban_count'] / len(matches_df)
    std_bans_df = std.copy()

    # 2. Эффект бана на общую победу
    # Для каждого героя: среди матчей, где он был забанен,
    # какой win_rate у игроков (result == WIN)
    df = matches_df[['match_idx', 'result', 'banned']].copy()
    df['is_win'] = (df['result'].str.upper() == 'WIN').astype(int)
    rows = []
    for hero in std_bans_df['hero'].head(10):
        mask = df['banned'].str.contains(hero, na=False)
        subset = df[mask]
        if len(subset) < 5:
            continue
        win_rate = subset['is_win'].mean()
        overall_rate = df['is_win'].mean()
        effect = win_rate - overall_rate
        rows.append({
            'hero': hero,
            'ban_rate': len(subset) / len(df),
            'win_rate_when_banned': win_rate,
            'effect': effect
        })
    ban_eff_df = pd.DataFrame(rows).sort_values('effect', ascending=False)

    # 3. Таргетированные баны
    # На какой герой чаще всего банят конкретные пары
    combos = {}
    for bans_list in matches_df['banned'].dropna().str.split(','):
        for i, h1 in enumerate(bans_list):
            for h2 in bans_list[i+1:]:
                combos.setdefault((h1,h2), 0)
                combos[(h1,h2)] += 1
    targ = [{'hero1': k[0], 'hero2': k[1], 'count': v} for k,v in combos.items()]
    targ_bans_df = pd.DataFrame(targ).sort_values('count', ascending=False)

    # Сохраняем результаты
    if output_dir:
        path_std = os.path.join(output_dir, "ban_analysis")
        os.makedirs(path_std, exist_ok=True)
        std_bans_df.head(10).to_csv(os.path.join(path_std, "standard_bans.csv"),
                                    index=False, encoding='utf-8-sig')
        ban_eff_df.head(10).to_csv(os.path.join(path_std, "ban_effects.csv"),
                                   index=False, encoding='utf-8-sig')
        targ_bans_df.to_csv(os.path.join(path_std, "targeted_bans.csv"),
                            index=False, encoding='utf-8-sig')
        print(f"[BanAnalysis] Результаты сохранены в папке: {path_std}")

    return std_bans_df, ban_eff_df, targ_bans_df
