"""Data cleaning, validation, and anomaly auditing for Volve Field production data."""

import logging
from dataclasses import dataclass
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class AnomalyRecord:
    """Structure for recording data hygiene anomalies."""
    date: str
    well_name: str
    column: str
    original_value: float
    corrected_value: float
    reason: str


class DataCleaner:
    """Cleans, validates, and audits Volve daily production records."""

    def __init__(self):
        self.anomalies: list[AnomalyRecord] = []

    def clean(self, raw_df: pd.DataFrame) -> tuple[pd.DataFrame, list[AnomalyRecord]]:
        """Performs full cleaning, returns (cleaned_df, anomaly_log)."""
        df = raw_df.copy()
        self.anomalies.clear()

        # 1. Normalize dates and sort chronologically
        df["DATEPRD"] = pd.to_datetime(df["DATEPRD"])
        df = df.sort_values(by=["DATEPRD", "NPD_WELL_BORE_NAME"]).reset_index(drop=True)

        # 2. Audit and correct negative production/injection volumes
        volume_cols = ["BORE_OIL_VOL", "BORE_GAS_VOL", "BORE_WAT_VOL", "BORE_WI_VOL"]
        for col in volume_cols:
            if col not in df.columns:
                continue

            neg_mask = (df[col] < 0) & df[col].notna()
            for idx in df[neg_mask].index:
                orig_val = float(df.loc[idx, col])
                corrected_val = 0.0
                well = str(df.loc[idx, "NPD_WELL_BORE_NAME"])
                date_str = str(df.loc[idx, "DATEPRD"].strftime("%Y-%m-%d"))

                self.anomalies.append(
                    AnomalyRecord(
                        date=date_str,
                        well_name=well,
                        column=col,
                        original_value=orig_val,
                        corrected_value=corrected_val,
                        reason="Negative volume adjustment (reconciliation artifact clipped to 0)",
                    )
                )
                df.loc[idx, col] = corrected_val

        # 3. Clean and standardize operational hours & uptime
        # Max hours per day capped at 24.0 for standard uptime calculations
        df["ON_STREAM_HRS_CLEAN"] = df["ON_STREAM_HRS"].fillna(0.0)
        df["UPTIME_PCT"] = (df["ON_STREAM_HRS_CLEAN"] / 24.0 * 100.0).clip(lower=0.0, upper=100.0)

        # 4. Compute liquid volume (Oil + Water)
        oil = df["BORE_OIL_VOL"].fillna(0.0)
        water = df["BORE_WAT_VOL"].fillna(0.0)
        gas = df["BORE_GAS_VOL"].fillna(0.0)
        wi = df["BORE_WI_VOL"].fillna(0.0)

        df["BORE_LIQ_VOL"] = oil + water

        # 5. Compute Water Cut (%) and Gas-Oil Ratio (GOR in Sm3/Sm3)
        # Water Cut = Water / (Oil + Water) * 100
        # If total liquids are zero, water cut is 0
        total_liq = df["BORE_LIQ_VOL"]
        df["WATER_CUT_PCT"] = np.where(total_liq > 0, (water / total_liq) * 100.0, 0.0)

        # GOR = Gas / Oil (Sm3/Sm3)
        df["GOR_SM3_SM3"] = np.where(oil > 0, gas / oil, np.nan)

        # 6. Flag shut-in days
        # A producer is considered shut-in if on-stream hours == 0 or total liquid == 0
        is_producer = df["WELL_TYPE"] == "OP"
        df["IS_SHUT_IN"] = False
        df.loc[is_producer & ((df["ON_STREAM_HRS_CLEAN"] == 0) | (df["BORE_LIQ_VOL"] == 0)), "IS_SHUT_IN"] = True

        is_injector = df["WELL_TYPE"] == "WI"
        df.loc[is_injector & ((df["ON_STREAM_HRS_CLEAN"] == 0) | (wi == 0)), "IS_SHUT_IN"] = True

        # 7. Add calendar helpers
        df["YEAR"] = df["DATEPRD"].dt.year
        df["YEAR_MONTH"] = df["DATEPRD"].dt.to_period("M").astype(str)

        logger.info(
            "Cleaned %d records across %d wells with %d anomalies recorded.",
            len(df),
            df["NPD_WELL_BORE_NAME"].nunique(),
            len(self.anomalies),
        )

        return df, list(self.anomalies)
