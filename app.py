# """Streamlit dashboard for Volve Project Analyzer.
# This frontend loads the same data pipeline used by main.py and displays
# interactive Plotly figures defined in src/plotly_viz.py.
#
# Run with:
#   .\\.venv\\Scripts\\Activate.ps1   # or source .venv/bin/activate on *nix
#   streamlit run app.py
#"""

import streamlit as st
from src.data_loader import DataLoader
from src.data_cleaner import DataCleaner
from src.analytics import VolveAnalytics  # assuming this class exists
from src.plotly_viz import (
    cumulative_production_figure,
    watercut_gor_figure,
    vrr_figure,
    well_production_figure,
)

st.set_page_config(page_title="Volve Analyzer Dashboard", layout="wide")

st.title("Volve Field Production Dashboard")

# Sidebar controls
st.sidebar.header("Filters")
well_options = []
date_range = None

# Load data
loader = DataLoader()
raw_df = loader.load_daily_data()
cleaner = DataCleaner()
clean_df, anomalies = cleaner.clean(raw_df)

# Analytics (for overall KPIs)
analytics = VolveAnalytics(clean_df, anomalies)

# Overall KPIs
col1, col2, col3, col4 = st.columns(4)
col1.metric("Cumulative Oil (MMbbl)", f"{analytics.cumulative_oil_mmbbl:,.2f}")
col2.metric("Cumulative Gas (MMscf)", f"{analytics.cumulative_gas_mmscf:,.2f}")
col3.metric("Cumulative Water Produced (MMbbl)", f"{analytics.cumulative_water_mmbbl:,.2f}")
col4.metric("VRR", f"{analytics.vrr:.3f}")

# Populate well selector after data is loaded
well_options = sorted(clean_df["NPD_WELL_BORE_NAME"].unique())
selected_well = st.sidebar.selectbox("Select Well", well_options, index=0)

# Main visualizations
st.subheader("Cumulative Production & Injection")
st.plotly_chart(cumulative_production_figure(clean_df), use_container_width=True)

st.subheader("Water Cut & GOR Trends")
st.plotly_chart(watercut_gor_figure(clean_df), use_container_width=True)

st.subheader("Voidage Replacement Ratio (VRR)")
st.plotly_chart(vrr_figure(clean_df), use_container_width=True)

st.subheader(f"Oil Production Profile – {selected_well}")
st.plotly_chart(well_production_figure(clean_df, selected_well), use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.info("Data anomalies audited and corrected are available in `output/reports/data_anomalies_audit.csv`.")
