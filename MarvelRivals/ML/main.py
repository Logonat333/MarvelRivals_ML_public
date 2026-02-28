# main.py

import os
import shutil
import tkinter as tk
from tkinter import filedialog
from datetime import datetime

from utils.data_loader import load_all_sheets

def main():
    # 1. Выбор исходного Excel-файла
    root = tk.Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(
        title="Выберите исходный Excel-файл",
        filetypes=[("Excel files", ("*.xlsx", "*.xls"))]
    )
    if not file_path:
        print("Файл не выбран, выходим.")
        return

    # 2. Папка отчёта с меткой времени
    base_report_dir = '/Users/grant/Documents/MR/ML_MR_v1/data/ML_report'
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_dir = os.path.join(base_report_dir, f'report_{timestamp}')
    os.makedirs(report_dir, exist_ok=True)

    # 3. Копирование файла
    base_name = os.path.basename(file_path)
    ml_name = f"ML_{base_name}"
    dest_path = os.path.join(report_dir, ml_name)
    shutil.copy(file_path, dest_path)
    print(f"Файл скопирован в папку отчёта: {dest_path}")

    # 4. Загрузка данных
    matches_df, players_df, history_df = load_all_sheets(dest_path)

    # 5. Импорт модулей
    import modules.classification   as cls
    import modules.regression       as reg
    import modules.anomaly          as an
    import modules.causal_analysis  as ca
    import modules.synergy_graph    as sg
    import modules.ban_analysis     as ba
    import modules.recommender      as rec
    import modules.counter_pick     as cp
    import modules.resource_gap     as rg
    import modules.explainable      as expl
    import modules.report           as rpt

    # 6. Запуск анализа
    cls_res           = cls.run(matches_df, history_df, report_dir)
    reg_res           = reg.run(matches_df, players_df, history_df, report_dir)
    anomaly_count     = an.run(matches_df, history_df, report_dir)
    causal_dict       = ca.run(matches_df, players_df, history_df, report_dir)
    synergy_results   = sg.run(matches_df, players_df, history_df, report_dir)
    std_bans_df, ban_eff_df, targ_bans_df = ba.run(matches_df, players_df, history_df, report_dir)
    rec_list          = rec.run(matches_df, players_df, history_df, report_dir)
    counter_df        = cp.run(matches_df, players_df, history_df, report_dir)
    resource_gap_df   = rg.run(matches_df, players_df, history_df, report_dir)
    expl.run(matches_df, history_df, report_dir)

    # 7. Генерация итогового отчёта
    rpt.generate_report(
        report_dir,
        cls_res,
        reg_res,
        anomaly_count,
        causal_dict,
        synergy_results,
        std_bans_df,
        ban_eff_df,
        targ_bans_df,
        rec_list,
        counter_df,
        resource_gap_df
    )

    print("Готово! Все файлы отчёта сохранены в:", report_dir)


if __name__ == "__main__":
    main()
