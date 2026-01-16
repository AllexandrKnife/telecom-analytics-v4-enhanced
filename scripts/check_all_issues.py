"""Проверка ML Score и булевых значений на всех листах."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_010113.xlsx'

sheets = [
    '01_Аномальные_контракты',
    '02_Аномальные_каналы',
    '03_Фантомные_каналы',
    '04_Межрег_убыт_контракты',
    '05_Межрег_убыт_каналы'
]

print('=== ПРОВЕРКА ML SCORE И БУЛЕВЫХ ЗНАЧЕНИЙ ===\n')

for sheet in sheets:
    try:
        df = pd.read_excel(file, sheet)
        print(f'\n{sheet}:')
        print(f'  Строк: {len(df)}')
        
        # 1. ML Score
        ml_cols = [c for c in df.columns if 'ML' in c or 'score' in c.lower()]
        if ml_cols:
            for col in ml_cols:
                zeros = (df[col] == 0).sum()
                non_zeros = (df[col] != 0).sum()
                print(f'  {col}: {zeros} нулей, {non_zeros} не-нулей')
        
        # 2. Булевы колонки
        bool_cols = []
        for col in df.columns:
            if df[col].dtype == 'object':
                unique_vals = df[col].dropna().unique()
                if any(str(v) in ['True', 'False'] for v in unique_vals):
                    bool_cols.append(col)
        
        if bool_cols:
            print(f'  Булевы колонки (True/False): {len(bool_cols)}')
            for col in bool_cols[:3]:
                print(f'    - {col}: {df[col].value_counts().to_dict()}')
        
    except Exception as e:
        print(f'  Ошибка: {e}')

print('\n=== ИТОГ ===')
print('Проверка завершена')
