"""Финальная проверка всех исправлений."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_010113.xlsx'

sheets = {
    '01_Аномальные_контракты': ['ML score контракта'],
    '02_Аномальные_каналы': ['ML score', 'Флаг_аномалия_аренды', 'Флаг_аномалия_канала', 'Флаг_фантомный'],
    '03_Фантомные_каналы': ['Флаг_фантомный', 'Флаг_аномалия_аренды', 'Флаг_аномалия_канала'],
    '05_Межрег_убыт_каналы': ['Флаг_межрегиональный', 'Флаг_межфилиальный'],
}

print('=== ФИНАЛЬНАЯ ПРОВЕРКА ВСЕХ ИСПРАВЛЕНИЙ ===\n')

all_ok = True

for sheet, cols_to_check in sheets.items():
    try:
        df = pd.read_excel(file, sheet)
        print(f'{sheet}: {len(df)} строк')
        
        for col in cols_to_check:
            if col in df.columns:
                dtype = df[col].dtype
                unique = df[col].unique()
                
                # Проверка ML score
                if 'ML' in col or 'score' in col:
                    zeros = (df[col] == 0).sum()
                    non_zeros = (df[col] != 0).sum()
                    if non_zeros > 0:
                        print(f'  ✅ {col}: {non_zeros} не-нулей, диапазон [{df[col].min():.6f}, {df[col].max():.6f}]')
                    else:
                        print(f'  ❌ {col}: ВСЕ НУЛИ!')
                        all_ok = False
                
                # Проверка булевых флагов
                elif 'Флаг' in col:
                    has_bool = any(str(v) in ['True', 'False'] for v in unique if pd.notna(v))
                    if has_bool:
                        print(f'  ❌ {col}: содержит True/False вместо 0/1')
                        all_ok = False
                    elif dtype in ['int64', 'int32', 'float64']:
                        print(f'  ✅ {col}: числовой тип ({dtype}), значения: {sorted([v for v in unique if pd.notna(v)])}')
                    else:
                        print(f'  ⚠️ {col}: тип {dtype}, значения: {unique[:5]}')
            else:
                print(f'  ⚠️ {col}: ОТСУТСТВУЕТ')
        
        print()
    except Exception as e:
        print(f'  ❌ Ошибка: {e}\n')
        all_ok = False

print('=' * 60)
if all_ok:
    print('✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО!')
else:
    print('❌ ОБНАРУЖЕНЫ ПРОБЛЕМЫ')
