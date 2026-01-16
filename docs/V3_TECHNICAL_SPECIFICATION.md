# Technical Specification: PandasAI_Project_v3 → v4 Migration

## 1. Executive Summary
- **Purpose**: Migration of the economic security analysis pipeline from a Pandas-based architecture to a high-performance DuckDB + Polars architecture.
- **Current Architecture (v3)**: Python, Pandas, Scikit-learn. Processing time: ~60-120s.
- **Target Architecture (v4)**: DuckDB (SQL OLAP), Polars (ETL), Scikit-learn (ML). 
- **Goal**: Maintain 100% logic parity while improving performance and maintainability.

## 2. Architecture
### 2.1 Data Flow
```mermaid
graph TD
    Excel[Excel Input] -->|pandas/calamine| IO[Core IO (Load & Clean)]
    IO -->|DataFrame| Quality[Data Quality Check]
    Quality -->|Clean DF| Calc[Calculations (Margin SSOT)]
    Calc -->|Enriched DF| Diagnostics[Diagnostics Modules]
    Diagnostics -->|Features| ML[Isolation Forest]
    ML -->|Anomalies| Report[Report Generation]
    Report -->|Excel| Output[Final Report]
```

### 2.2 Key Entities
- **Contract**: An aggregation of channels. Unique ID: `contract_id`.
- **Channel**: Minimum unit of analysis. Unique ID: `channel_id`.
- **Phantom Channel**: A channel with revenue < 0.01 but cost > 0.
- **Interregional Contract**: A contract containing channels that span across defined regions.

---

## 3. Module Analysis

### 3.1 analysis_v2/core/io.py
**Function**: `load_and_clean`
*Status: Pending## 4. Detailed Module Analysis

### 4.1. Core Data Loading (`analysis_v2/core/io.py`)

**Function:** `load_and_clean()`

*   **Contract:**
    *   **Input:** None (reads from `config.INPUT_PATH` or cache).
    *   **Output:** `pd.DataFrame` (cleaned, validated, with `df.attrs` metadata).
    *   **Side Effects:** Creates parquet cache in `cache/v2/`. Logs validation warnings.

*   **Process Flow:**
    1.  **Cache Check:** Checks if parquet cache exists and is newer than source Excel. If yes, loads parquet (fast path).
    2.  **Excel Load:** If no cache, reads Excel using `pd.read_excel`.
    3.  **Minimal Prep:**
        *   Drops fully empty rows.
        *   Strips whitespace from column names.
        *   Converts identifying columns to `category` (`COL_CONTRACT`, `Филиал затрат`, `COL_SEGMENT`, `Поставщик (наименование НФС)`).
        *   Extracts data period from `date_calendar`.
    4.  **Zero vs Missing:** Flags `is_zero_` vs `is_missing_` for financial columns (Revenue, Cost, Margin). Stores stats in `df.attrs`.
    5.  **Numeric Cleaning (`_clean_numeric_columns`):**
        *   `Проект на включение` -> `has_connect_project` (bool).
        *   `Дата вывода` -> `has_disconnect_project` (bool).
        *   Dates converted via `pd.to_datetime` (dayfirst=True).
        *   Percentages (`Маржинальность по ресурсу %`, `Маржа контракта %`) converted via `to_numeric_percent`.
        *   Formatting check: Warns if percent values are small (<3) indicating potential decimal vs percent incorrect storage.
        *   General numeric conversion for other columns.
    6.  **Branch Normalization:** Removes suffix " - ВК" from `COL_BRANCH`, `Филиал выручки`, `Филиал затрат`.
    7.  **Constant Removal:** Removes `Валюта ЗП` and other auto-detected constant columns (threshold 95%), protecting key geo/manager columns.
    8.  **Validation (`_validate_data`):**
        *   **Negative Revenue:** Warns, logs top 10. `KEEP_NEGATIVE_REVENUE` config controls if kept or NaN'd. Adding `has_negative_revenue` flag.
        *   **Negative Costs:** **Error**. Replaced with 0. Originals saved in `Затраты_исходные`.
        *   **Margin Mismatch:** Checks `Margin = Revenue - Cost` (tolerance 1 rub). Warns.
        *   **Duplicates:** Checks `[Contract, Channel, Date]`. Aggregates financials (SUM), Clients (Join), others (First).
        *   **Phantom Channels:** defined as `(Rev=0 or NaN) AND (Cost > 0)`.
            *   Log top 10.
            *   `REMOVE_PHANTOM_CHANNELS` config controls removal.
    9.  **Data Quality Detection:** Checks unsupported types, skewness, correlations, imbalanced categories.
    10. **Filtering (`_filter_data`):**
        *   Excludes contracts matching `EXCLUDE_CONTRACT_PATTERNS`.
        *   Excludes `COL_RESOURCE_STATUS` == `FILTER_RESOURCE_STATUS_VALUE` (e.g. "Отключен").

*   **Key Constants:**
    *   `CACHE_ENABLED`: bool
    *   `KEEP_NEGATIVE_REVENUE`: bool
    *   `REMOVE_DUPLICATES`: bool
    *   `REMOVE_PHANTOM_CHANNELS`: bool
    *   `MARGIN_STORAGE_FORMAT`: 'percent' vs 'decimal'

### 4.2. Financial Calculations (`analysis_v2/core/calculations.py` & `margin_utils.py`)

**Function:** `calculate_margin_pct_safe_series`

*   **Contract:**
    *   **Input:** `revenue` (Series), `cost` (Series), `loss` (Optional Series), `clip_range` (tuple).
    *   **Output:** `pd.Series` (float).
*   **Business Logic:**
    1.  **Validation:** `revenue > MIN_REVENUE_FOR_MARGIN_PCT` (default threshold). If less, returns `NaN`.
    2.  **Formula:** `((Revenue - Cost) / Revenue) * 100`.
    3.  **Loss Handling:** If `loss` series provided and `loss < 0`, margin is `-loss`.
    4.  **Clipping:** Results clipped to `[-200, 200]` (default).
    5.  **Edge Cases:**
        *   `Revenue <= 0` -> `NaN`.
        *   `NaN` inputs -> `NaN`.

**Function:** `margin_rub_series`
*   **Logic:** `Revenue - Cost`. optional rounding.

### 4.3. Contract Diagnostics (`analysis_v2/core/contract_anomaly.py`)

**Function:** `detect_contract_anomalies()`

*   **Contract:**
    *   **Input:** `df_contracts` (aggregated).
    *   **Output:** DataFrame with `contract_ml_score`, `is_contract_anomaly`, `anomaly_rank`.
*   **Algorithm:** `IsolationForest` (sklearn).
    *   `n_estimators=250`, `contamination=0.02`.
*   **Features:**
    *   Log-transformed: `log_revenue_year`, `log_cost_year`, `log_abs_loss_year`.
    *   Raw: `Маржа_контракта`, `Количество_каналов`, `Убыточных_каналов`, `Доходных_каналов`, `Месяцев_в_данных`.
    *   One-Hot: `Филиал основной`, `Сегмент`.
    *   Boolean: `Стратегический`.
*   **Preprocessing:** `StandardScaler`. FillNaN with 0.
*   **Fallback:** If sklearn missing or < 50 rows, returns scores = 0.

### 4.4. Reports Logic: Inter-Regional (`analysis_v2/reports/renderers/diagnostics/inter_region.py`)

**Logic for Sheets 04 & 05**

*   **Definition: Inter-Regional (Межрегиональность):**
    *   `RegCost` = Clean(`Регион затрат`)
    *   `RegRev` = Clean(`Регион выручки`)
    *   **True if:** `RegCost != NaN` AND `RegRev != NaN` AND `RegCost != RegRev`.
*   **Definition: Inter-Branch (Межфилиальность):**
    *   `BrCost` = Clean(`Филиал затрат`)
    *   `BrRev` = Clean(`Филиал выручки`)
    *   **True if:** `BrCost != NaN` AND `BrRev != NaN` AND `BrCost != BrRev`.
*   **Definition: Lossy Channel (Убыточный канал):**
    *   `MarginRub < 0` (calculated as `Rev - Cost` or from source).
*   **Filter for Report:**
    *   `is_loss AND (is_inter_region OR is_inter_branch)`.

---

## 5. Business Rules & Configuration

### 5.1. Data Processing Flags (`config/__init__.py`)

| Constant | Value | Purpose |
|----------|-------|---------|
| `CACHE_ENABLED` | `True` | Use Parquet cache for faster loading |
| `USE_POLARS` | `True` | Enable Polars for heavy computations |
| `USE_PANDERA` | `True` | Enable schema validation |
| `PANDERA_STRICT` | `False` | Soft mode (warnings only) |
| `INCLUDE_LEGACY_EXCEL_SHEETS` | `False` | Disable old effect calculation sheets |
| `REMOVE_PHANTOM_CHANNELS` | `False` | Keep phantoms for Sheet 03 |
| `REMOVE_DUPLICATES` | `True` | Aggregate duplicates |
| `KEEP_NEGATIVE_REVENUE` | `False` | Replace negative revenue with NaN |
| `MARGIN_STORAGE_FORMAT` | `'decimal'` | Margin stored as 0.10 (not 10.0) |

### 5.2. Filtering Rules (`config/__init__.py`)

| Rule | Value | Description |
|------|-------|-------------|
| `FILTER_RESOURCE_STATUS_VALUE` | `"Планируется отказ"` | Exclude resources with this status |
| `EXCLUDE_CONTRACT_PATTERNS` | `[]` | Contract patterns to exclude (empty = disabled) |

### 5.3. Margin Thresholds (`config/margins.py`)

**Contract-Level:**
| Threshold | Value | Usage |
|-----------|-------|-------|
| `CONTRACT_LOW_MARGIN_PCT` | `10.0%` | Low-margin contract threshold |
| `CONTRACT_PROFITABLE_MARGIN_PCT` | `10.0%` | Profitable contract threshold |
| `CONTRACT_BRANCH_MARGIN_DEVIATION_PCT` | `5.0 pp` | Branch deviation from contract avg |

**Channel-Level:**
| Threshold | Value | Usage |
|-----------|-------|-------|
| `CHANNEL_LOW_MARGIN_PCT` | `10.0%` | Low-margin channel threshold |

**Critical Thresholds:**
| Threshold | Value | Usage |
|-----------|-------|-------|
| `CRITICAL_MARGIN_PCT` | `3.0%` | Critical situation threshold |
| `MARGIN_CRITICAL_FOR_OWN` | `5.0%` | CAPEX candidate threshold |
| `MARGIN_CHEAPER_THRESHOLD` | `10.0%` | Re-rent recommendation |
| `MARGIN_CHEAPER_THRESHOLD_STRATEGIC` | `8.0%` | Re-rent for strategic contracts |
| `MIN_REVENUE_FOR_MARGIN_PCT` | `1000.0 руб` | Min revenue for % calculation |

### 5.4. Economic Effect Parameters (`config/margins.py`)

| Parameter | Value | Description |
|-----------|-------|-------------|
| `TARGET_CONTRACT_MARGIN_PCT` | `10.0%` | Target margin for optimization |
| `MIN_COST_FOR_OPTIMIZATION` | `500,000 руб/год` | Min cost to include in optimization |
| `MIN_ABS_LOSS_FOR_DISCONNECT` | `100,000 руб/год` | Min loss to disconnect contract |
| `CAN_MOVE_TO_OWN_MAX_MONTHS` | `24 months` | Max CAPEX payback period |
| `CHEAPER_SAVINGS_CONSERVATIVE_PCT` | `12%` | Conservative re-rent savings |
| `CHEAPER_SAVINGS_MAX_PCT` | `30%` | Optimistic re-rent savings |
| `OWN_SAVINGS_MAX_PCT` | `50%` | Max savings from own network |
| `OWN_SAVINGS_REDUCTION_COEF` | `0.5` | Conservative CAPEX effect reduction |

### 5.5. CAPEX Parameters (`config/assumptions.py`)

| Parameter | Value | Description |
|-----------|-------|-------------|
| `CAPEX_PER_CHANNEL` | `30,000,000 руб` | **ESTIMATE** per channel |
| `CAPEX_CLUSTER_DISCOUNT` | `30%` | Discount for clustered channels |
| `BASE_CAPEX_OWN` | `5,000,000 руб` | Base CAPEX project cost |
| `MIN_CONTRACT_DAYS_FOR_CAPEX` | `365 days` | Min contract duration for CAPEX |
| `STRATEGIC_PENALTY_PCT` | `10%` | Early termination penalty |

**Regional CAPEX Coefficients** (`config/capex_config.py`):
- Поволжье (base): `1.00` (Казань, Самара, Нижний Новгород)
- Урал: `1.05-1.10` (Пермь, Екатеринбург, Уфа)
- Западная Сибирь: `1.20-1.30` (Тюмень, Сургут)

**Own Network Cost Reduction by Segment** (`config/assumptions.py`):
- KEY: `25%`
- LA: `15%`
- ME/SE/SH: `20%`
- Default: `15%`

### 5.6. Column Mappings (`config/__init__.py`)

**Financial:**
- `COL_REVENUE_CONTRACT` = `"Выручка по контракту"`
- `COL_COST_CONTRACT` = `"Затраты по контракту"`
- `COL_MARGIN_CONTRACT_RUB` = `"Маржинальность по контракту руб"`
- `COL_MARGIN_CONTRACT_PCT` = `"Маржинальность по контракту %"`

**Identifiers:**
- `COL_CONTRACT` = `"Контракт"`
- `COL_SEGMENT` = `"Сегмент"`
- `COL_CLIENT` = `"Наименование клиента"`
- `COL_MANAGER` = `"Менеджер клиента"`

**Geography:**
- `COL_REGION_REVENUE` = `"Регион выручки"`
- `COL_REGION_COST` = `"Регион затрат"`
- `COL_BRANCH` = `"Филиал основной"`

**Status:**
- `COL_STATUS` = `"Финансовый статус ресурса"`
- `COL_RESOURCE_STATUS` = `"Статус ресурса"`
- `COL_GEOGRAPHIC` = `"Географический признак ресурса"`

---

## 7. Critical Business Logic

### 7.1. Phantom Channels
*   **Condition:** `(Revenue == 0 OR Revenue is NaN) AND (Cost > 0 AND Cost is not NaN)`.
*   **Handling:**
    *   In `io.py`: Logged mostly. Can be removed if `REMOVE_PHANTOM_CHANNELS=True`.
    *   In Reports: Treated as -100% margin (mechanically via safe margin calc usually returning NaN, but explicitly handled in `inter_region.py` logic: `if Rev=0, Cost>0 -> Margin=-100%`).

### 7.2. Duplicates
*   **Keys:** `['Контракт', 'Канал', 'date_calendar']`.
*   **Resolution:**
    *   Financials: `SUM`.
    *   Categoricals: `FIRST` (non-null).
    *   Clients: `JOIN` string with " | ".

### 7.3. Branch Normalization
*   **Rule:** Remove suffix " - ВК" from branch names.
    *   Example: "Москва - ВК" -> "Москва".

## 8. Financial Baseline (Ground Truth)

**Source:** `output/baseline_report_v2.0.5_2026-01-14.xlsx`

**Extraction Script:** `scripts/extract_baseline.py`

**Usage:**
```bash
python scripts/extract_baseline.py
```

**Expected Metrics:**

| Sheet | Row Count | Total Loss (руб) | Notes |
|-------|-----------|------------------|-------|
| 04_Межрег_убыт_контракты | **224** | **3,032,101,816.00** | Inter-regional contracts |
| 05_Межрег_убыт_каналы | **189** | **3,032,101,817.00** | Inter-regional channels |

> **Note:** 1 руб difference between sheets due to rounding in aggregation (contract-level vs channel-level).

**Validation Criteria for v4:**
- Row counts must match exactly (tolerance: 0)
- Financial totals tolerance: ±1 руб (acceptable rounding difference)

---

## 8. Migration Strategy

### 8.1. SQL vs Python Split

**Move to DuckDB SQL:**
*   Data loading and initial cleaning
*   Aggregations (contract summaries, channel details)
*   Filtering logic (inter-regional, phantom channels)
*   Basic calculations (margin in rubles)

**Keep in Python:**
*   ML models (IsolationForest for anomaly detection)
*   Complex margin percentage logic (edge cases, clipping)
*   Excel report generation and styling
*   Data quality validation (Pandera schemas)

### 8.2. Adapter Layer

**Purpose:** Bridge between DuckDB SQL results and Python/Pandas code.

**Key Functions:**
*   `sql_to_pandas(query: str) -> pd.DataFrame`
*   `validate_schema(df: pd.DataFrame, schema: Schema) -> bool`
*   `apply_margin_pct(df: pd.DataFrame) -> pd.DataFrame`

### 8.3. Testing Strategy

**Baseline Comparison:**
*   Row counts per sheet (tolerance: 0)
*   Financial totals (tolerance: ±1 руб due to rounding)
*   Column presence and order

**Unit Tests:**
*   Each SQL query tested with synthetic data
*   Margin calculation edge cases
*   Inter-regional logic (all combinations of Region/Branch)

**Integration Tests:**
*   Full pipeline: Excel → DuckDB → Python → Excel
*   Compare v3 vs v4 outputs cell-by-cell

---

## 9. Next Steps

1.  **Run Baseline Extraction:** Execute `scripts/extract_baseline.py` and update Section 7.
2.  **Analyze P1 Modules:** `contract_diagnostics.py`, `rent_anomaly.py`.
3.  **Extract Config Constants:** Document all thresholds from `config/`.
4.  **Write SQL Prototypes:** Start with `load_and_clean` logic in DuckDB.
5.  **Build Adapter Layer:** Create `sql_to_pandas` bridge.
6.  **Implement Tests:** Baseline comparison framework.
