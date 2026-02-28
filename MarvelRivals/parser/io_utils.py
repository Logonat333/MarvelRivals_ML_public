# io_utils.py

import os
import pandas as pd
from datetime import datetime
from config import DATA_DIR

def save_to_excel(player_id: str, matches: list, players: list) -> str:
    """
    Сохраняет два листа в Excel:
      - Matches
      - Players
    Имя: <player_id>_<dd.MM.YYYY/HH:mm>.xlsx
    """
    now_str = datetime.now().strftime("%d.%m.%Y/%H:%M")
    filename = f"{player_id}_{now_str}.xlsx"
    full_path = os.path.join(DATA_DIR, filename)

    os.makedirs(os.path.dirname(full_path), exist_ok=True)

    with pd.ExcelWriter(full_path, engine="openpyxl") as w:
        pd.DataFrame([m.__dict__ for m in matches]) \
          .to_excel(w, sheet_name="Matches", index=False)
        pd.DataFrame([p.__dict__ for p in players]) \
          .to_excel(w, sheet_name="Players", index=False)

    return full_path
