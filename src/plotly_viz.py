"""Plotly visualization utilities for the Volve Project Analyzer.

Provides functions that accept cleaned DataFrames and return Plotly Figure objects
used in the Streamlit dashboard (app.py).
Mirrors the reservoir engineering visualizations from src/visualizer.py with full interactivity.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def cumulative_production_figure(df: pd.DataFrame) -> go.Figure:
    """Create an interactive dual-axis line chart of cumulative oil, gas, water production, and water injection.

    Parameters
    ----------
    df : pd.DataFrame
        Cleaned daily production data.

    Returns
    -------
    go.Figure
        Plotly figure with cumulative series.
    """
    field_daily = (
        df.groupby("DATEPRD")
        .agg(
            Oil=("BORE_OIL_VOL", lambda s: s.fillna(0).sum()),
            Gas=("BORE_GAS_VOL", lambda s: s.fillna(0).sum()),
            Water=("BORE_WAT_VOL", lambda s: s.fillna(0).sum()),
            WI=("BORE_WI_VOL", lambda s: s.fillna(0).sum()),
        )
        .reset_index()
        .sort_values("DATEPRD")
    )

    field_daily["Cum_Oil_MMsm3"] = field_daily["Oil"].cumsum() / 1e6
    field_daily["Cum_Water_MMsm3"] = field_daily["Water"].cumsum() / 1e6
    field_daily["Cum_WI_MMsm3"] = field_daily["WI"].cumsum() / 1e6
    field_daily["Cum_Gas_Bsm3"] = field_daily["Gas"].cumsum() / 1e9

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(
            x=field_daily["DATEPRD"],
            y=field_daily["Cum_Oil_MMsm3"],
            name="Cum Oil (Million Sm³)",
            line=dict(color="#2ca02c", width=2.5),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=field_daily["DATEPRD"],
            y=field_daily["Cum_Water_MMsm3"],
            name="Cum Produced Water (Million Sm³)",
            line=dict(color="#1f77b4", width=2, dash="dash"),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=field_daily["DATEPRD"],
            y=field_daily["Cum_WI_MMsm3"],
            name="Cum Water Injected (Million Sm³)",
            line=dict(color="#17becf", width=2, dash="dot"),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=field_daily["DATEPRD"],
            y=field_daily["Cum_Gas_Bsm3"],
            name="Cum Gas (Billion Sm³)",
            line=dict(color="#ff7f0e", width=2),
        ),
        secondary_y=True,
    )

    fig.update_layout(
        title="Volve Field Cumulative Production & Water Injection",
        xaxis_title="Date",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        template="plotly_white",
    )
    fig.update_yaxes(title_text="Liquids Volume (Million Sm³)", secondary_y=False)
    fig.update_yaxes(title_text="Gas Volume (Billion Sm³)", secondary_y=True)

    return fig


def watercut_gor_figure(df: pd.DataFrame) -> go.Figure:
    """Create subplots showing water cut progression and GOR evolution for primary producers."""
    primary_producers = ["15/9-F-12", "15/9-F-14", "15/9-F-11", "15/9-F-1 C"]
    colors = {
        "15/9-F-12": "#1f77b4",
        "15/9-F-14": "#ff7f0e",
        "15/9-F-11": "#2ca02c",
        "15/9-F-1 C": "#d62728",
    }

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=("Water Cut Progression (% Water in Total Liquid)", "Gas-Oil Ratio (GOR) Evolution (Sm³/Sm³)"),
    )

    for well in primary_producers:
        w_df = df[df["NPD_WELL_BORE_NAME"] == well].sort_values("DATEPRD")
        active = w_df[w_df["BORE_LIQ_VOL"] > 5].copy()

        if not active.empty:
            active["wc_smooth"] = active["WATER_CUT_PCT"].rolling(14, min_periods=1, center=True).mean()
            active["gor_smooth"] = active["GOR_SM3_SM3"].rolling(14, min_periods=1, center=True).mean()

            fig.add_trace(
                go.Scatter(
                    x=active["DATEPRD"],
                    y=active["wc_smooth"],
                    name=f"{well} (Water Cut)",
                    legendgroup=well,
                    line=dict(color=colors.get(well, "#333333"), width=2),
                ),
                row=1,
                col=1,
            )

            fig.add_trace(
                go.Scatter(
                    x=active["DATEPRD"],
                    y=active["gor_smooth"],
                    name=f"{well} (GOR)",
                    legendgroup=well,
                    showlegend=False,
                    line=dict(color=colors.get(well, "#333333"), width=2),
                ),
                row=2,
                col=1,
            )

    fig.update_layout(
        height=650,
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    )
    fig.update_yaxes(title_text="Water Cut (%)", range=[0, 100], row=1, col=1)
    fig.update_yaxes(title_text="GOR (Sm³/Sm³)", row=2, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=1)

    return fig


def vrr_figure(df: pd.DataFrame) -> go.Figure:
    """Voidage Replacement Ratio chart: Cumulative Water Injected vs Cumulative Liquid Produced."""
    field_daily = (
        df.groupby("DATEPRD")
        .agg(
            Oil=("BORE_OIL_VOL", lambda s: s.fillna(0).sum()),
            Water=("BORE_WAT_VOL", lambda s: s.fillna(0).sum()),
            WI=("BORE_WI_VOL", lambda s: s.fillna(0).sum()),
        )
        .reset_index()
        .sort_values("DATEPRD")
    )

    field_daily["Cum_Liq_MMsm3"] = (field_daily["Oil"] + field_daily["Water"]).cumsum() / 1e6
    field_daily["Cum_WI_MMsm3"] = field_daily["WI"].cumsum() / 1e6

    max_val = max(field_daily["Cum_Liq_MMsm3"].max(), field_daily["Cum_WI_MMsm3"].max()) * 1.05

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=field_daily["Cum_Liq_MMsm3"],
            y=field_daily["Cum_WI_MMsm3"],
            name="Actual Injection vs Liquid Voidage",
            mode="lines",
            line=dict(color="#1f77b4", width=2.5),
            customdata=field_daily["DATEPRD"].dt.strftime("%Y-%m-%d"),
            hovertemplate="Date: %{customdata}<br>Cum Liquids: %{x:.2f} MM Sm³<br>Cum WI: %{y:.2f} MM Sm³<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0, max_val],
            y=[0, max_val],
            name="1:1 Balance (VRR = 1.0)",
            mode="lines",
            line=dict(color="black", dash="dash", width=1.5),
        )
    )

    fig.update_layout(
        title="Volve Field Voidage Replacement Tracking (VRR)",
        xaxis_title="Cumulative Liquids Produced (Million Sm³)",
        yaxis_title="Cumulative Water Injected (Million Sm³)",
        template="plotly_white",
        legend=dict(x=0.05, y=0.95),
    )

    return fig


def well_production_figure(df: pd.DataFrame, well_name: str) -> go.Figure:
    """Time-series of daily and 7-day rolling oil production for a single well."""
    well_df = df[df["NPD_WELL_BORE_NAME"] == well_name].sort_values("DATEPRD").copy()
    well_df["oil_rolling"] = well_df["BORE_OIL_VOL"].rolling(7, min_periods=1, center=True).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=well_df["DATEPRD"],
            y=well_df["BORE_OIL_VOL"],
            name="Daily Rate (Sm³/d)",
            mode="markers",
            marker=dict(size=4, color="#a1d99b", opacity=0.6),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=well_df["DATEPRD"],
            y=well_df["oil_rolling"],
            name="7-Day Rolling Avg (Sm³/d)",
            mode="lines",
            line=dict(color="#2ca02c", width=2.5),
        )
    )

    fig.update_layout(
        title=f"Oil Production Profile - {well_name}",
        xaxis_title="Date",
        yaxis_title="Oil Rate (Sm³/day)",
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    return fig
