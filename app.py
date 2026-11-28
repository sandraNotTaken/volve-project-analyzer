"""Streamlit dashboard for Volve Project Analyzer.

This frontend supports both the built-in Volve Field telemetry dataset
and arbitrary custom production datasets via drag-and-drop file upload with
smart column auto-detection.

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
from src.schema_mapper import (
    CANONICAL_COLUMNS,
    auto_detect_columns,
    standardize_dataframe,
)
from src.plotly_viz import (
    cumulative_production_figure,
    watercut_gor_figure,
    vrr_figure,
    well_production_figure,
)

st.set_page_config(
    page_title="Production Analyzer Dashboard",
    layout="wide",
)


@st.cache_data
def load_default_data():
    loader = DataLoader()
    raw_df = loader.load_daily_data()
    cleaner = DataCleaner()
    clean_df, anomalies = cleaner.clean(raw_df)
    return clean_df, anomalies


# Sidebar Controls
st.sidebar.header("Dataset Source")
data_source = st.sidebar.radio(
    "Select Source",
    ["Default Dataset (Volve Field Demo)", "Upload Custom Dataset"],
)

clean_df = None
anomalies = []
dataset_title = "Volve Field (Block 15/9, Norwegian North Sea)"

if data_source == "Default Dataset (Volve Field Demo)":
    clean_df, anomalies = load_default_data()
else:
    uploaded_file = st.sidebar.file_uploader(
        "Upload Production File",
        type=["csv", "xlsx", "xls"],
        help="Upload daily or periodic production data in CSV or Excel format.",
    )

    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith(".csv"):
                raw_custom_df = pd.read_csv(uploaded_file)
            else:
                raw_custom_df = pd.read_excel(uploaded_file)

            st.sidebar.success(f"Loaded: {uploaded_file.name} ({len(raw_custom_df):,} rows)")
            dataset_title = f"Custom Dataset: {uploaded_file.name}"

            # Auto-detect columns
            detected = auto_detect_columns(list(raw_custom_df.columns))

            with st.sidebar.expander("Column Mapping Settings", expanded=False):
                st.caption("Review or adjust detected column mappings:")
                all_cols = ["None"] + list(raw_custom_df.columns)
                user_mapping = {}

                for canon_key, canon_label in CANONICAL_COLUMNS.items():
                    default_choice = detected.get(canon_key)
                    default_idx = (
                        all_cols.index(default_choice)
                        if default_choice in all_cols
                        else 0
                    )
                    selected_col = st.selectbox(
                        f"{canon_label}",
                        all_cols,
                        index=default_idx,
                        key=f"col_map_{canon_key}",
                    )
                    user_mapping[canon_key] = None if selected_col == "None" else selected_col

            # Standardize and clean
            standard_df = standardize_dataframe(raw_custom_df, user_mapping)
            cleaner = DataCleaner()
            clean_df, anomalies = cleaner.clean(standard_df)

        except Exception as e:
            st.sidebar.error(f"Error processing file: {e}")
            st.error(f"Failed to process custom dataset: {e}")
    else:
        st.info("Please upload a CSV or Excel production file in the sidebar to begin, or switch back to the Default Dataset.")

if clean_df is not None and not clean_df.empty:
    analytics = VolveAnalytics(clean_df, anomalies)
    field_summary = analytics.compute_field_summary()
    well_summary_df = analytics.compute_well_summary()

    # Header
    st.title("Production Analyzer Dashboard")
    st.markdown(f"Reservoir engineering and production analytics for **{dataset_title}**.")

    # Overall Field KPIs
    st.subheader("Field Performance Overview")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Cumulative Oil",
        f"{field_summary['cumulative_oil']['mmbbl']:,.2f} MMbbl",
        f"{field_summary['cumulative_oil']['sm3']:,.0f} Sm³",
    )
    col2.metric(
        "Cumulative Gas",
        f"{field_summary['cumulative_gas']['mmscf']:,.1f} MMscf",
        f"{field_summary['cumulative_gas']['sm3']:,.0f} Sm³",
    )
    col3.metric(
        "Produced Water",
        f"{field_summary['cumulative_produced_water']['mmbbl']:,.2f} MMbbl",
        f"Water Cut: {field_summary['overall_water_cut_pct']}%",
    )
    col4.metric(
        "Voidage Replacement (VRR)",
        f"{field_summary['voidage_replacement_ratio_surface']:.3f}",
        f"Injected: {field_summary['cumulative_water_injected']['mmbbl']:.2f} MMbbl",
    )

    st.markdown("---")

    # Visualizations in Tabs
    tab1, tab2, tab3 = st.tabs(
        ["Field Recovery & Pressure", "Water Cut & GOR Progression", "Wellbore Diagnostics"]
    )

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
            m4.metric(
                "Active Days / Uptime",
                f"{w_row['Active Days']} d",
                f"{w_row['Avg Uptime (%)']:.1f}%",
            )

        st.plotly_chart(
            well_production_figure(clean_df, selected_well), use_container_width=True
        )

    st.markdown("---")

    # Performance Table and Data Hygiene
    with st.expander("Wellbore Performance Summary Table"):
        st.dataframe(well_summary_df, use_container_width=True)

    with st.expander(f"Data Hygiene & Anomaly Audit ({len(anomalies)} anomalies logged)"):
        if anomalies:
            anom_df = pd.DataFrame([a.__dict__ for a in anomalies])
            st.dataframe(anom_df, use_container_width=True)
        else:
            st.write("No anomalies detected.")
