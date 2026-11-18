"""Streamlit dashboard for Volve Project Analyzer.

This frontend loads the data pipeline and displays interactive Plotly figures.

Run with:
    .\\.venv\\Scripts\\Activate.ps1
    streamlit run app.py
"""

from pathlib import Path
import streamlit as st
import pandas as pd

from src.data_loader import DataLoader
from src.data_cleaner import DataCleaner
from src.analytics import VolveAnalytics
from src.plotly_viz import (
    cumulative_production_figure,
    watercut_gor_figure,
    vrr_figure,
    well_production_figure,
)

st.set_page_config(
    page_title="Volve Field Production Dashboard",
    page_icon="🛢️",
    layout="wide",
)


@st.cache_data
def load_and_process_data():
    loader = DataLoader()
    raw_df = loader.load_daily_data()
    cleaner = DataCleaner()
    clean_df, anomalies = cleaner.clean(raw_df)
    return clean_df, anomalies


clean_df, anomalies = load_and_process_data()
analytics = VolveAnalytics(clean_df, anomalies)
field_summary = analytics.compute_field_summary()
well_summary_df = analytics.compute_well_summary()

# Header
st.title("🛢️ Volve Field Production Analyzer Dashboard")
st.markdown(
    "Interactive reservoir engineering and production analytics for Equinor's open-access **Volve Field** dataset (Block 15/9, Norwegian North Sea)."
)

# Overall Field KPIs
st.subheader("Field Performance Overview")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Cumulative Oil", f"{field_summary['cumulative_oil']['mmbbl']:,.2f} MMbbl", f"{field_summary['cumulative_oil']['sm3']:,.0f} Sm³")
col2.metric("Cumulative Gas", f"{field_summary['cumulative_gas']['mmscf']:,.1f} MMscf", f"{field_summary['cumulative_gas']['sm3']:,.0f} Sm³")
col3.metric("Produced Water", f"{field_summary['cumulative_produced_water']['mmbbl']:,.2f} MMbbl", f"Water Cut: {field_summary['overall_water_cut_pct']}%")
col4.metric("Voidage Replacement (VRR)", f"{field_summary['voidage_replacement_ratio_surface']:.3f}", f"Injected: {field_summary['cumulative_water_injected']['mmbbl']:.2f} MMbbl")

st.markdown("---")

# Visualizations in Tabs
tab1, tab2, tab3 = st.tabs(["Field Recovery & Pressure", "Water Cut & GOR Progression", "Wellbore Diagnostics"])

with tab1:
    st.subheader("Cumulative Production and Water Injection")
    st.plotly_chart(cumulative_production_figure(clean_df), use_container_width=True)

    st.subheader("Voidage Replacement Ratio (VRR)")
    st.plotly_chart(vrr_figure(clean_df), use_container_width=True)

with tab2:
    st.subheader("Water Cut & GOR Evolution (Primary Producers)")
    st.plotly_chart(watercut_gor_figure(clean_df), use_container_width=True)

with tab3:
    st.subheader("Individual Wellbore Production Profile")
    well_options = sorted(clean_df["NPD_WELL_BORE_NAME"].unique())
    selected_well = st.selectbox("Select Wellbore", well_options, index=0)

    # Show metrics for the selected well
    well_stats = well_summary_df[well_summary_df["Wellbore"] == selected_well]
    if not well_stats.empty:
        w_row = well_stats.iloc[0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Well Type", str(w_row["Type"]))
        m2.metric("Cumulative Oil", f"{w_row['Cum Oil (MMbbl)']:.2f} MMbbl")
        m3.metric("Water Cut", f"{w_row['Water Cut (%)']:.1f}%")
        m4.metric("Active Days / Uptime", f"{w_row['Active Days']} d", f"{w_row['Avg Uptime (%)']:.1f}%")

    st.plotly_chart(well_production_figure(clean_df, selected_well), use_container_width=True)

st.markdown("---")

# Performance Table and Data Hygiene
with st.expander("📊 Wellbore Performance Summary Table"):
    st.dataframe(well_summary_df, use_container_width=True)

with st.expander(f"🔍 Data Hygiene & Anomaly Audit ({len(anomalies)} anomalies logged)"):
    if anomalies:
        anom_df = pd.DataFrame([a.__dict__ for a in anomalies])
        st.dataframe(anom_df, use_container_width=True)
    else:
        st.write("No anomalies detected.")
