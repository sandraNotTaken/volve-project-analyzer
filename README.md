# Volve Field Production Analyzer 🛢️

A comprehensive Python analytics and reservoir engineering pipeline for analyzing, auditing, and visualizing production telemetry from Equinor's open-access **Volve Field** dataset (Block 15/9, Norwegian North Sea).

---

## 📌 Executive Summary & Field Profile

The Volve field was operated by Equinor (formerly Statoil) and produced oil and gas from 2008 until decommissioning in 2016. High-rate water injection was utilized throughout the field lifecycle for pressure support and voidage maintenance.

| Field Metric | Value (Metric Sm³) | Value (Oilfield Units) |
| :--- | :--- | :--- |
| **Field Lifecycle** | 2007-09-01 to 2016-12-01 | **3,380 days (~9.2 years)** |
| **Cumulative Oil Produced** | **10,033,830.7 Sm³** | **63.11 MMbbl** |
| **Cumulative Gas Produced** | **1,474,862,437.8 Sm³** | **52,084.3 MMscf (52.1 Bcf)** |
| **Cumulative Produced Water** | **15,318,211.5 Sm³** | **96.35 MMbbl** |
| **Cumulative Water Injected** | **30,330,133.5 Sm³** | **190.77 MMbbl** |
| **Overall Field Water Cut** | **60.4%** | — |
| **Overall Gas-Oil Ratio (GOR)** | **147.0 Sm³/Sm³** | **825.3 scf/bbl** |
| **Voidage Replacement Ratio (VRR)**| **1.196** | — |
| **Total Wellbores Profiled** | **7 wells** (5 producers, 2 injectors) | — |

---

## 🏆 Wellbore Performance Breakdown

The field's recovery was heavily concentrated in two prolific wellbores: **`15/9-F-12`** and **`15/9-F-14`**, which together contributed **84.9%** of the field's total oil production.

| Wellbore | Role | Active Days | Avg Uptime | Cum Oil (MMbbl) | Water Cut | Peak Oil (Sm³/d) | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`15/9-F-12`** | Producer (OP) | 2,838 | 88.9% | **28.81** | 59.9% | 5,901.8 | Top producer; sustained plateau through 2010. |
| **`15/9-F-14`** | Producer (OP) | 2,724 | 85.6% | **24.80** | 64.4% | 5,644.4 | Secondary anchor well; high recovery efficiency. |
| **`15/9-F-11`** | Producer (OP) | 1,122 | 93.0% | **7.22** | 48.7% | 2,064.6 | Infill producer brought online in 2013. |
| **`15/9-F-1 C`** | Producer/Inj | 438 | 55.8% | **1.12** | 53.8% | 1,549.8 | Converted wellbore with high late-life water cut. |
| **`15/9-F-15 D`** | Producer (OP) | 769 | 75.9% | **0.93** | 26.1% | 513.1 | Marginal infill well with lower productivity index. |
| **`15/9-F-5`** | Injector/Prod | 2,676 | 76.7% | **0.26** | 24.7% | 396.8 | Primary water injector converted late-life to producer. |
| **`15/9-F-4`** | Injector (WI) | 2,830 | 80.5% | 0.00 | 0.0% | 0.0 | Dedicated water injector for pressure maintenance. |

---

## 🔍 Data Hygiene & Anomaly Auditing

The daily dataset (15,634 records) was programmatically audited for physical and sensor integrity:
* **Negative Water Volumes**: 4 records contain negative daily water readings (e.g. `-457.84 Sm³` on `15/9-F-12` in August 2012). These represent retrospective fiscal meter reconciliation adjustments. The cleaner logs these anomalies to `output/reports/data_anomalies_audit.csv` and clips them to 0.0 for physical rate continuity.
* **Well Role Transitions**: Wellbore `15/9-F-5` was drilled as an injector and later produced oil for 144 days; `15/9-F-1 C` underwent injection testing. The pipeline handles mixed-role wells without skewing production statistics.
* **Shut-In Detection**: Differentiates between non-producing shut-in periods (`ON_STREAM_HRS == 0` or rate == 0) and flowing production to prevent artificial depression of operating averages.

---

## 📈 Visualizations Generated

The analyzer automatically exports high-resolution (150 DPI) figures to `output/figures/`:

1. **Field Cumulative Recovery (`field_cumulative_production.png`)**:
   Tracks cumulative Oil, Gas, Produced Water, and Water Injection across the field's lifespan.
2. **Well Production Profiles (`well_oil_production_profiles.png`)**:
   7-day smoothed production rate curves for all wellbores highlighting peak production and exponential decline trajectories.
3. **Water Cut & GOR Progression (`water_cut_and_gor_trends.png`)**:
   Evolution of water breakthrough (% water in total liquids) and Gas-Oil Ratio ($Sm^3/Sm^3$) for key producers.
4. **Voidage Replacement Ratio (`voidage_replacement_ratio.png`)**:
   Cumulative Water Injected vs Total Liquids Produced, benchmarking against the 1:1 voidage replacement line ($VRR = 1.196$).

---

## 🚀 Getting Started

### 1. Prerequisites
* Python 3.10+ (tested with Python 3.14)
* Virtual environment (`.venv`)

### 2. Installation
```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install requirements
pip install -r requirements.txt
```

### 3. Running the Analyzer
```powershell
# Run full analysis (loads data, exports reports, generates all figures)
python main.py

# Run without generating plots (sub-second cached run)
python main.py --no-plots

# Force reload from raw Excel (bypassing CSV cache)
python main.py --force-reload

# Launch interactive Streamlit web dashboard
streamlit run app.py
```

---

## 📂 Repository Structure

```
volve-project-analyzer/
├── data/
│   ├── volve-production-data.xlsx  # Raw Equinor dataset (2.34 MB)
│   └── .cache/                     # Auto-generated CSV cache for fast re-runs
├── output/
│   ├── figures/                    # High-res reservoir & production plots
│   │   ├── field_cumulative_production.png
│   │   ├── voidage_replacement_ratio.png
│   │   ├── water_cut_and_gor_trends.png
│   │   └── well_oil_production_profiles.png
│   └── reports/                    # Tabular CSV and JSON summaries
│       ├── data_anomalies_audit.csv
│       ├── field_summary.json
│       └── well_performance_summary.csv
├── src/
│   ├── __init__.py
│   ├── data_loader.py              # Excel reader with transparent caching
│   ├── data_cleaner.py             # Anomaly auditor, shut-in detector & cleaner
│   ├── analytics.py                # Petroleum engineering calculations & KPIs
│   ├── visualizer.py               # Publication-grade Matplotlib plots
│   ├── plotly_viz.py               # Interactive Plotly figures for web dashboard
│   └── schema_mapper.py            # Auto-detection & mapping for custom datasets
├── app.py                          # Streamlit web dashboard (Volve + custom datasets)
├── main.py                         # CLI entry point
├── requirements.txt                # Pinned dependencies
├── .gitignore                      # Git exclusion rules
└── README.md                       # Documentation
```

---

## Universal Dataset Support
The Streamlit dashboard (`app.py`) natively supports any arbitrary oilfield production dataset in addition to the default Volve data:
* **Drag-and-Drop Ingestion**: Upload any daily or periodic `.csv` or `.xlsx` production telemetry file.
* **Smart Column Auto-Detection**: Uses fuzzy alias matching to map disparate operator column names (`Date`, `Well Name`, `Oil`, `Gas`, `Water`, `Water Injection`, `Operating Hours`, `Well Type`).
* **Manual Override**: Interactive sidebar column mapper allows immediate manual tuning if non-standard headers are supplied.

---

## 📄 License & Attribution
Data sourced from the **Equinor Volve Data Village** under the open-access Volve license. All engineering metrics and code released under the MIT License.
