# utils/data_loader.py

import pandas as pd

def load_all_sheets(path):
    """
    Загружает листы Matches, Players и историю корректировок (лист '1') из Excel.
    Если лист истории отсутствует, возвращает пустой DataFrame с колонками ['data','comment'].
    """
    xls = pd.ExcelFile(path)
    sheets = xls.sheet_names

    # Проверяем наличие обязательных листов
    if 'Matches' not in sheets or 'Players' not in sheets:
        raise ValueError("Ожидаются листы 'Matches' и 'Players' в файле.")

    matches = pd.read_excel(xls, sheet_name='Matches')
    players = pd.read_excel(xls, sheet_name='Players')

    # Пытаемся загрузить лист истории корректировок
    if '1' in sheets:
        history = pd.read_excel(xls, sheet_name='1')
        # Переименовываем первые два столбца в ['data','comment']
        cols = history.columns.tolist()
        if len(cols) >= 2:
            history = history.rename(columns={cols[0]: 'data', cols[1]: 'comment'})
        else:
            history = pd.DataFrame(columns=['data', 'comment'])
    else:
        # Если листа нет, создаём пустой
        history = pd.DataFrame(columns=['data', 'comment'])

    return matches, players, history
