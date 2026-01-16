import duckdb
from pathlib import Path
import pandas as pd

# Найдем последнюю БД
files = sorted(Path("output/v2").glob("*.duckdb"), key=lambda x: x.stat().st_mtime)
if not files:
    print("No DB files found!")
    exit(1)
    
db_path = files[-1]
print(f"Opening DB: {db_path}")

con = duckdb.connect(str(db_path))

try:
    with open("debug_output.txt", "w", encoding="utf-8") as f:
        msg = f"Opening DB: {db_path}\n"
        print(msg)
        f.write(msg)
        
        # Ищем строки с большим расхождением
        msg = "\n--- Checking for Discrepancies > 1.0% ---\n"
        print(msg)
        f.write(msg)
        
        query = '''
        SELECT "Контракт", "Маржа %", "Выручка", "Затраты",
               (("Выручка" - "Затраты") / "Выручка" * 100) as calc_check,
               ("Маржа %" - (("Выручка" - "Затраты") / "Выручка" * 100)) as diff
        FROM raw_data 
        WHERE "Выручка" > 1000
          AND ABS(diff) > 1.0
        ORDER BY ABS(diff) DESC
        LIMIT 10
        '''
        
        df = con.execute(query).fetchdf()
        
        if df.empty:
            msg = "✅ No discrepancies found > 1.0%!\n"
            print(msg)
            f.write(msg)
        else:
            msg = f"⚠️ Found {len(df)} rows with discrepancies:\n"
            print(msg)
            f.write(msg)
            print(df)
            f.write(df.to_string() + "\n")
        
except Exception as e:
    print(f"Error: {e}")

finally:
    con.close()
