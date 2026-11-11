"""Petroleum engineering analytics and production profiling for Volve Field."""

import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from src.data_cleaner import AnomalyRecord

logger = logging.getLogger(__name__)

# Standard conversion constants (Metric Sm3 to Oilfield units)
SM3_TO_BBL = 6.28981077
SM3_TO_SCF = 35.3146667
MMSCF_FACTOR = 1e6


class VolveAnalytics:
    """Computes field and well-level production KPIs, decline metrics, and waterflood ratios."""

    def __init__(self, cleaned_df: pd.DataFrame, anomalies: list[AnomalyRecord] | None = None):
        self.df = cleaned_df.copy()
        self.anomalies = anomalies or []

    def compute_field_summary(self) -> dict:
        """Calculates total cumulative field recovery and reservoir KPIs."""
        prod = self.df[self.df["WELL_TYPE"] == "OP"]
        inj = self.df[self.df["WELL_TYPE"] == "WI"]

        cum_oil_sm3 = float(prod["BORE_OIL_VOL"].fillna(0).sum())
        cum_gas_sm3 = float(prod["BORE_GAS_VOL"].fillna(0).sum())
        cum_wat_sm3 = float(prod["BORE_WAT_VOL"].fillna(0).sum())
        cum_wi_sm3 = float(inj["BORE_WI_VOL"].fillna(0).sum())

        cum_liq_sm3 = cum_oil_sm3 + cum_wat_sm3
        field_water_cut = (cum_wat_sm3 / cum_liq_sm3 * 100.0) if cum_liq_sm3 > 0 else 0.0
        field_gor_sm3 = (cum_gas_sm3 / cum_oil_sm3) if cum_oil_sm3 > 0 else 0.0
        field_gor_scf_bbl = field_gor_sm3 * (SM3_TO_SCF / SM3_TO_BBL)
        vrr = (cum_wi_sm3 / cum_liq_sm3) if cum_liq_sm3 > 0 else 0.0

        min_date = self.df["DATEPRD"].min()
        max_date = self.df["DATEPRD"].max()
        field_days = (max_date - min_date).days + 1

        summary = {
            "field_name": "Volve (Block 15/9, North Sea)",
            "operator": "Equinor (formerly Statoil)",
            "start_date": min_date.strftime("%Y-%m-%d"),
            "end_date": max_date.strftime("%Y-%m-%d"),
            "duration_days": int(field_days),
            "total_records": int(len(self.df)),
            "unique_wells": int(self.df["NPD_WELL_BORE_NAME"].nunique()),
            "cumulative_oil": {
                "sm3": round(cum_oil_sm3, 2),
                "stb": round(cum_oil_sm3 * SM3_TO_BBL, 2),
                "mmbbl": round((cum_oil_sm3 * SM3_TO_BBL) / 1e6, 3),
            },
            "cumulative_gas": {
                "sm3": round(cum_gas_sm3, 2),
                "scf": round(cum_gas_sm3 * SM3_TO_SCF, 2),
                "mmscf": round((cum_gas_sm3 * SM3_TO_SCF) / MMSCF_FACTOR, 2),
            },
            "cumulative_produced_water": {
                "sm3": round(cum_wat_sm3, 2),
                "stb": round(cum_wat_sm3 * SM3_TO_BBL, 2),
                "mmbbl": round((cum_wat_sm3 * SM3_TO_BBL) / 1e6, 3),
            },
            "cumulative_water_injected": {
                "sm3": round(cum_wi_sm3, 2),
                "stb": round(cum_wi_sm3 * SM3_TO_BBL, 2),
                "mmbbl": round((cum_wi_sm3 * SM3_TO_BBL) / 1e6, 3),
            },
            "overall_water_cut_pct": round(field_water_cut, 2),
            "overall_gor_sm3_sm3": round(field_gor_sm3, 2),
            "overall_gor_scf_bbl": round(field_gor_scf_bbl, 2),
            "voidage_replacement_ratio_surface": round(vrr, 3),
        }

        return summary

    def compute_well_summary(self) -> pd.DataFrame:
        """Computes comprehensive per-well operational and production KPIs."""
        records = []
        for well, group in self.df.groupby("NPD_WELL_BORE_NAME"):
            well_types = list(group["WELL_TYPE"].unique())
            types_str = "/".join(well_types)

            oil = group["BORE_OIL_VOL"].fillna(0)
            gas = group["BORE_GAS_VOL"].fillna(0)
            wat = group["BORE_WAT_VOL"].fillna(0)
            wi = group["BORE_WI_VOL"].fillna(0)
            hrs = group["ON_STREAM_HRS_CLEAN"]

            cum_oil = float(oil.sum())
            cum_gas = float(gas.sum())
            cum_wat = float(wat.sum())
            cum_wi = float(wi.sum())
            cum_liq = cum_oil + cum_wat

            wc = (cum_wat / cum_liq * 100.0) if cum_liq > 0 else 0.0
            gor = (cum_gas / cum_oil) if cum_oil > 0 else 0.0

            active_days = int((hrs > 0).sum())
            shut_in_days = int((hrs == 0).sum())
            total_days = len(group)
            uptime_avg = float(group["UPTIME_PCT"].mean())

            peak_oil_idx = oil.idxmax() if oil.max() > 0 else None
            peak_oil_rate = float(oil.loc[peak_oil_idx]) if peak_oil_idx is not None else 0.0
            peak_oil_date = (
                group.loc[peak_oil_idx, "DATEPRD"].strftime("%Y-%m-%d")
                if peak_oil_idx is not None
                else "N/A"
            )

            # Average flowing rates on active producing days
            mean_active_oil = float(oil[oil > 0].mean()) if (oil > 0).any() else 0.0
            mean_active_wi = float(wi[wi > 0].mean()) if (wi > 0).any() else 0.0

            # Downhole pressure & choke averages when producing
            p_downhole = group.loc[group["AVG_DOWNHOLE_PRESSURE"] > 0, "AVG_DOWNHOLE_PRESSURE"]
            mean_p_downhole = float(p_downhole.mean()) if len(p_downhole) > 0 else np.nan

            choke = group.loc[group["AVG_CHOKE_SIZE_P"] > 0, "AVG_CHOKE_SIZE_P"]
            mean_choke = float(choke.mean()) if len(choke) > 0 else np.nan

            records.append({
                "Wellbore": well,
                "Type": types_str,
                "First Date": group["DATEPRD"].min().strftime("%Y-%m-%d"),
                "Last Date": group["DATEPRD"].max().strftime("%Y-%m-%d"),
                "Total Days": total_days,
                "Active Days": active_days,
                "Shut-in Days": shut_in_days,
                "Avg Uptime (%)": round(uptime_avg, 1),
                "Cum Oil (Sm3)": round(cum_oil, 1),
                "Cum Oil (MMbbl)": round((cum_oil * SM3_TO_BBL) / 1e6, 3),
                "Cum Gas (MMsm3)": round(cum_gas / 1e6, 2),
                "Cum Water (Sm3)": round(cum_wat, 1),
                "Cum WI (Sm3)": round(cum_wi, 1),
                "Water Cut (%)": round(wc, 1),
                "Peak Oil Rate (Sm3/d)": round(peak_oil_rate, 1),
                "Peak Date": peak_oil_date,
                "Mean Active Oil (Sm3/d)": round(mean_active_oil, 1),
                "Mean Active WI (Sm3/d)": round(mean_active_wi, 1),
                "Avg Downhole P (bar)": round(mean_p_downhole, 1) if not np.isnan(mean_p_downhole) else np.nan,
                "Avg Choke (%)": round(mean_choke, 1) if not np.isnan(mean_choke) else np.nan,
            })

        df_summary = pd.DataFrame(records).sort_values(by="Cum Oil (Sm3)", ascending=False).reset_index(drop=True)
        return df_summary

    def compute_field_time_series(self) -> pd.DataFrame:
        """Aggregates field production and injection by date."""
        field_daily = self.df.groupby("DATEPRD").agg(
            Daily_Oil=("BORE_OIL_VOL", lambda s: s.fillna(0).sum()),
            Daily_Gas=("BORE_GAS_VOL", lambda s: s.fillna(0).sum()),
            Daily_Water=("BORE_WAT_VOL", lambda s: s.fillna(0).sum()),
            Daily_WI=("BORE_WI_VOL", lambda s: s.fillna(0).sum()),
        ).reset_index()

        field_daily["Cum_Oil"] = field_daily["Daily_Oil"].cumsum()
        field_daily["Cum_Gas"] = field_daily["Daily_Gas"].cumsum()
        field_daily["Cum_Water"] = field_daily["Daily_Water"].cumsum()
        field_daily["Cum_WI"] = field_daily["Daily_WI"].cumsum()
        field_daily["Cum_Liq"] = field_daily["Cum_Oil"] + field_daily["Cum_Water"]

        total_liq = field_daily["Daily_Oil"] + field_daily["Daily_Water"]
        field_daily["Water_Cut_Pct"] = np.where(total_liq > 0, (field_daily["Daily_Water"] / total_liq) * 100.0, 0.0)
        field_daily["GOR_Sm3_Sm3"] = np.where(field_daily["Daily_Oil"] > 0, field_daily["Daily_Gas"] / field_daily["Daily_Oil"], np.nan)

        return field_daily

    def export_reports(self, output_dir: Path | str) -> dict[str, Path]:
        """Saves summary JSON, well summary CSV, and anomaly audit log."""
        out = Path(output_dir)
        reports_dir = out / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        field_sum = self.compute_field_summary()
        field_path = reports_dir / "field_summary.json"
        with open(field_path, "w", encoding="utf-8") as f:
            json.dump(field_sum, f, indent=4)

        well_df = self.compute_well_summary()
        well_path = reports_dir / "well_performance_summary.csv"
        well_df.to_csv(well_path, index=False)

        anomaly_path = reports_dir / "data_anomalies_audit.csv"
        if self.anomalies:
            df_anom = pd.DataFrame([a.__dict__ for a in self.anomalies])
            df_anom.to_csv(anomaly_path, index=False)
        else:
            pd.DataFrame(columns=["date", "well_name", "column", "original_value", "corrected_value", "reason"]).to_csv(anomaly_path, index=False)

        return {
            "field_summary": field_path,
            "well_summary": well_path,
            "anomalies_audit": anomaly_path,
        }
