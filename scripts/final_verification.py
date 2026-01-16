"""Final verification of Sheet 01 fixes."""
import pandas as pd
import sys

v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_003427.xlsx'

print('=== SHEET 01: FINAL VERIFICATION ===\n')

v4 = pd.read_excel(v4_file, '01_Аномальные_контракты')

# 1. ML Score check
ml_zeros = (v4["ML score контракта"] == 0).sum()
ml_min = v4["ML score контракта"].min()
ml_max = v4["ML score контракта"].max()

print('1. ML Score:')
print(f'   Zeros: {ml_zeros} of {len(v4)}')
print(f'   Range: {ml_min:.6f} to {ml_max:.6f}')
ml_ok = ml_zeros == 0
print(f'   Status: {"OK" if ml_ok else "FAIL"}')

# 2. Strategic check
print('\n2. Strategic (is_strategic):')
print(v4['Стратегический'].value_counts().sort_index())
print(f'   Type: {v4["Стратегический"].dtype}')

strategic_by_segment = v4[v4['Стратегический']==1]['Сегмент'].value_counts()
print('\n   Strategic segments:')
for seg, count in strategic_by_segment.items():
    print(f'     {seg}: {count}')

# Verify logic
errors = 0
for _, row in v4.iterrows():
    seg = str(row['Сегмент']) if pd.notna(row['Сегмент']) else ''
    expected = 1 if (seg == 'KEY' or seg.startswith('G')) else 0
    if row['Стратегический'] != expected:
        errors += 1
        if errors <= 3:
            print(f'   ERROR: Contract {row["Контракт"]}, segment={seg}, is_strategic={row["Стратегический"]}, expected={expected}')

strategic_ok = errors == 0 and v4['Стратегический'].dtype in ['int64', 'int32']
print(f'\n   Errors: {errors}')
print(f'   Status: {"OK" if strategic_ok else "FAIL"}')

# Final result
print('\n=== RESULT ===')
if ml_ok and strategic_ok:
    print('ALL FIXES VERIFIED SUCCESSFULLY')
    sys.exit(0)
else:
    print('ISSUES FOUND:')
    if not ml_ok:
        print('  - ML Score has problems')
    if not strategic_ok:
        print('  - Strategic flag has problems')
    sys.exit(1)
