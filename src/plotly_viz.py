# """Plotly visualization utilities for the Volve Project Analyzer.
# Provides functions that accept cleaned DataFrames and return Plotly Figure objects
# used in the Streamlit dashboard (app.py).
# Mirrors the Matplotlib visualizations in src/visualizer.py but adds interactivity.
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

def cumulative_production_figure(df: pd.DataFrame) -> go.Figure:
    """Create a line chart of cumulative oil, gas, water production and water injection.
    Parameters
    ----------
    df: pd.DataFrame
        Cleaned daily production data with columns 'DATEPRD', 'BORE_OIL_VOL',
        'BORE_GAS_VOL', 'BORE_WAT_VOL', 'BORE_WI_VOL'.
    Returns
    -------
    go.Figure
        Plotly figure with four cumulative series.
    """
    # Compute cumulative sums
    cum = df.copy()
    cum = cum.sort_values('DATEPRD')
    cum['cum_oil'] = cum['BORE_OIL_VOL'].cumsum()
    cum['cum_gas'] = cum['BORE_GAS_VOL'].cumsum()
    cum['cum_water'] = cum['BORE_WAT_VOL'].cumsum()
    cum['cum_inj'] = cum['BORE_WI_VOL'].cumsum()

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=cum['DATEPRD'], y=cum['cum_oil'], name='Oil (Sm³)', mode='lines'))
    fig.add_trace(go.Scatter(x=cum['DATEPRD'], y=cum['cum_gas'], name='Gas (Sm³)', mode='lines'))
    fig.add_trace(go.Scatter(x=cum['DATEPRD'], y=cum['cum_water'], name='Produced Water (Sm³)', mode='lines'))
    fig.add_trace(go.Scatter(x=cum['DATEPRD'], y=cum['cum_inj'], name='Water Injected (Sm³)', mode='lines'))
    fig.update_layout(title='Cumulative Production & Injection', xaxis_title='Date', yaxis_title='Cumulative Volume (Sm³)', hovermode='x unified')
    return fig

def watercut_gor_figure(df: pd.DataFrame) -> go.Figure:
    """Dual‑axis figure showing water cut % and GOR over time.
    """
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['DATEPRD'], y=df['WATER_CUT_PCT'], name='Water Cut %', yaxis='y1', mode='lines'))
    fig.add_trace(go.Scatter(x=df['DATEPRD'], y=df['GOR_SM3_SM3'], name='GOR (Sm³/Sm³)', yaxis='y2', mode='lines'))
    fig.update_layout(
        title='Water Cut and GOR Trends',
        xaxis_title='Date',
        yaxis=dict(title='Water Cut %', side='left'),
        yaxis2=dict(title='GOR (Sm³/Sm³)', overlaying='y', side='right'),
        hovermode='x unified'
    )
    return fig

def vrr_figure(df: pd.DataFrame) -> go.Figure:
    """Voidage Replacement Ratio chart: cumulative water injected vs total liquids produced.
    """
    cum = df.sort_values('DATEPRD')
    cum['cum_liq'] = (cum['BORE_OIL_VOL'] + cum['BORE_WAT_VOL']).cumsum()
    cum['cum_inj'] = cum['BORE_WI_VOL'].cumsum()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=cum['DATEPRD'], y=cum['cum_liq'], name='Cumulative Liquids Produced', mode='lines'))
    fig.add_trace(go.Scatter(x=cum['DATEPRD'], y=cum['cum_inj'], name='Cumulative Water Injected', mode='lines'))
    # 1:1 reference line
    max_val = max(cum['cum_liq'].max(), cum['cum_inj'].max())
    fig.add_trace(go.Scatter(x=[cum['DATEPRD'].min(), cum['DATEPRD'].max()], y=[max_val, max_val], name='VRR = 1', mode='lines', line=dict(dash='dash')))
    fig.update_layout(title='Voidage Replacement Ratio (VRR)', xaxis_title='Date', yaxis_title='Cumulative Volume (Sm³)', hovermode='x unified')
    return fig

def well_production_figure(df: pd.DataFrame, well_name: str) -> go.Figure:
    """Time‑series of oil production for a single well.
    """
    well_df = df[df['NPD_WELL_BORE_NAME'] == well_name].sort_values('DATEPRD')
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=well_df['DATEPRD'], y=well_df['BORE_OIL_VOL'], name='Oil Rate (Sm³/d)', mode='lines'))
    fig.update_layout(title=f'Oil Production Profile – {well_name}', xaxis_title='Date', yaxis_title='Oil Volume (Sm³)', hovermode='x unified')
    return fig
