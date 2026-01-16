#!/usr/bin/env python3
"""Проверка контрактов из v3 в базе v4."""
import duckdb

conn = duckdb.connect('output/v2/analysis_20260116_212055.duckdb')

print("Контракты из v3 в базе v4:")
print("="*80)

v3_contracts = ['17692', 'UB4D1', 'UE7XR']

for contract in v3_contracts:
    query = f"SELECT contract, is_contract_anomaly, contract_ml_score, anomaly_reason FROM contracts_with_anomalies WHERE contract = '{contract}'"
    df = conn.execute(query).fetchdf()
    
    if not df.empty:
        row = df.iloc[0]
        print(f"\nКонтракт: {contract}")
        print(f"  Аномалия: {row['is_contract_anomaly']}")
        print(f"  ML score: {row['contract_ml_score']:.6f}")
        print(f"  Причина: {row['anomaly_reason']}")
    else:
        print(f"\nКонтракт: {contract} - НЕ НАЙДЕН В БАЗЕ")

print("\n" + "="*80)
print("Все аномальные контракты в v4:")
print("="*80)

df_all = conn.execute("""
    SELECT contract, is_contract_anomaly, contract_ml_score, anomaly_reason 
    FROM contracts_with_anomalies 
    WHERE is_contract_anomaly = TRUE 
    ORDER BY contract_ml_score
""").fetchdf()

print(f"\nВсего аномальных контрактов: {len(df_all)}")
for _, row in df_all.iterrows():
    print(f"  {row['contract']}: score={row['contract_ml_score']:.6f}, {row['anomaly_reason'][:50]}")

conn.close()
