"""Schema mapper and auto-detection utilities for arbitrary petroleum production datasets."""

import re
from typing import Dict, List, Optional
import pandas as pd

# Standard target columns required by the analytics pipeline
CANONICAL_COLUMNS = {
    "DATEPRD": "Date",
    "NPD_WELL_BORE_NAME": "Well Name",
    "BORE_OIL_VOL": "Oil Volume",
    "BORE_GAS_VOL": "Gas Volume",
    "BORE_WAT_VOL": "Water Volume",
    "BORE_WI_VOL": "Water Injection Volume",
    "ON_STREAM_HRS": "Operating Hours (optional)",
    "WELL_TYPE": "Well Type (optional)",
}

# Common column name patterns for fuzzy/alias matching
ALIAS_PATTERNS = {
    "DATEPRD": [
        r"^dateprd$",
        r"^production_?date$",
        r"^prod_?date$",
        r"^date$",
        r"^timestamp$",
        r"^day$",
        r"^time$",
    ],
    "NPD_WELL_BORE_NAME": [
        r"^npd_?well_?bore_?name$",
        r"^well_?bore_?name$",
        r"^well_?name$",
        r"^wellbore$",
        r"^well$",
        r"^well_?id$",
        r"^uwi$",
        r"^api_?number$",
    ],
    "BORE_OIL_VOL": [
        r"^bore_?oil_?vol.*$",
        r"^oil_?vol.*$",
        r"^oil_?rate.*$",
        r"^oil.*sm3.*$",
        r"^oil.*bbl.*$",
        r"^gross_?oil.*$",
        r"^oil$",
        r"^qo$",
    ],
    "BORE_GAS_VOL": [
        r"^bore_?gas_?vol.*$",
        r"^gas_?vol.*$",
        r"^gas_?rate.*$",
        r"^gas.*sm3.*$",
        r"^gas.*mcf.*$",
        r"^gas.*scf.*$",
        r"^gas$",
        r"^qg$",
    ],
    "BORE_WAT_VOL": [
        r"^bore_?wat_?vol.*$",
        r"^water_?vol.*$",
        r"^wat_?vol.*$",
        r"^water_?rate.*$",
        r"^water.*sm3.*$",
        r"^water.*bbl.*$",
        r"^produced_?water.*$",
        r"^water$",
        r"^wat$",
        r"^qw$",
    ],
    "BORE_WI_VOL": [
        r"^bore_?wi_?vol.*$",
        r"^water_?inj.*$",
        r"^inj_?water.*$",
        r"^wi_?vol.*$",
        r"^water_?injected.*$",
        r"^injection_?vol.*$",
        r"^inj_?rate.*$",
        r"^wi$",
        r"^qwi$",
    ],
    "ON_STREAM_HRS": [
        r"^on_?stream_?hrs.*$",
        r"^stream_?hrs.*$",
        r"^operating_?hours.*$",
        r"^hours_?on.*$",
        r"^hours_?online.*$",
        r"^uptime_?hrs.*$",
        r"^hours$",
        r"^hrs$",
    ],
    "WELL_TYPE": [
        r"^well_?type.*$",
        r"^bore_?type.*$",
        r"^well_?role.*$",
        r"^type$",
        r"^role$",
    ],
}


def normalize_col_name(col: str) -> str:
    """Strip whitespace and punctuation for pattern matching."""
    return re.sub(r"[^a-zA-Z0-9_]", "_", str(col).strip().lower()).strip("_")


def auto_detect_columns(df_columns: List[str]) -> Dict[str, Optional[str]]:
    """Automatically maps dataset columns to canonical pipeline columns based on common aliases."""
    mapping: Dict[str, Optional[str]] = {canon: None for canon in CANONICAL_COLUMNS}
    used_columns = set()

    for canon, patterns in ALIAS_PATTERNS.items():
        matched_col = None
        for pattern in patterns:
            for raw_col in df_columns:
                if raw_col in used_columns:
                    continue
                normalized = normalize_col_name(raw_col)
                if re.match(pattern, normalized):
                    matched_col = raw_col
                    break
            if matched_col:
                break

        if matched_col:
            mapping[canon] = matched_col
            used_columns.add(matched_col)

    return mapping


def standardize_dataframe(
    raw_df: pd.DataFrame,
    column_mapping: Dict[str, Optional[str]],
) -> pd.DataFrame:
    """Standardizes an arbitrary production DataFrame into canonical pipeline schema.

    Missing optional columns (like ON_STREAM_HRS or WELL_TYPE) are sensibly imputed.
    """
    df = pd.DataFrame()

    # 1. Map Date
    date_col = column_mapping.get("DATEPRD")
    if date_col and date_col in raw_df.columns:
        df["DATEPRD"] = pd.to_datetime(raw_df[date_col], errors="coerce")
    else:
        raise ValueError("A valid Date column is required.")

    # 2. Map Well Name
    well_col = column_mapping.get("NPD_WELL_BORE_NAME")
    if well_col and well_col in raw_df.columns:
        df["NPD_WELL_BORE_NAME"] = raw_df[well_col].astype(str)
    else:
        df["NPD_WELL_BORE_NAME"] = "FIELD_WELL_1"

    # 3. Map Volumes (fill missing with 0.0)
    for canon in ["BORE_OIL_VOL", "BORE_GAS_VOL", "BORE_WAT_VOL", "BORE_WI_VOL"]:
        col = column_mapping.get(canon)
        if col and col in raw_df.columns:
            df[canon] = pd.to_numeric(raw_df[col], errors="coerce").fillna(0.0)
        else:
            df[canon] = 0.0

    # 4. Map Operating Hours
    hrs_col = column_mapping.get("ON_STREAM_HRS")
    if hrs_col and hrs_col in raw_df.columns:
        df["ON_STREAM_HRS"] = pd.to_numeric(raw_df[hrs_col], errors="coerce").fillna(24.0)
    else:
        # If not supplied, assume 24 hours flowing when rate > 0
        df["ON_STREAM_HRS"] = 24.0

    # 5. Map Well Type (OP vs WI)
    type_col = column_mapping.get("WELL_TYPE")
    if type_col and type_col in raw_df.columns:
        raw_types = raw_df[type_col].astype(str).str.upper()
        # Normalize to 'OP' or 'WI'
        df["WELL_TYPE"] = raw_types.apply(
            lambda t: "WI" if any(w in t for w in ["INJ", "WI", "WATER_INJ"]) else "OP"
        )
    else:
        # Infer from volumetric behavior: if well only injects water and has zero oil/gas, mark as WI
        well_types = {}
        for well, group in df.groupby("NPD_WELL_BORE_NAME"):
            total_oil = group["BORE_OIL_VOL"].sum()
            total_wi = group["BORE_WI_VOL"].sum()
            if total_oil == 0 and total_wi > 0:
                well_types[well] = "WI"
            else:
                well_types[well] = "OP"
        df["WELL_TYPE"] = df["NPD_WELL_BORE_NAME"].map(well_types).fillna("OP")

    # Drop any records with invalid dates
    df = df.dropna(subset=["DATEPRD"]).reset_index(drop=True)
    return df
