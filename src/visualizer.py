"""Visualization suite for Volve Field production profiles and reservoir KPIs."""

import logging
from pathlib import Path
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Styling configuration
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.titlesize": 14,
})


class VolveVisualizer:
    """Generates publication-quality charts for the Volve Field dataset."""

    def __init__(self, cleaned_df: pd.DataFrame, output_dir: Path | str):
        self.df = cleaned_df.copy()
        self.output_dir = Path(output_dir) / "figures"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def plot_field_cumulative_production(self) -> Path:
        """Plots cumulative recovery of Oil, Gas, Produced Water, and Water Injection."""
        field_daily = self.df.groupby("DATEPRD").agg(
            Oil=("BORE_OIL_VOL", lambda s: s.fillna(0).sum()),
            Gas=("BORE_GAS_VOL", lambda s: s.fillna(0).sum()),
            Water=("BORE_WAT_VOL", lambda s: s.fillna(0).sum()),
            WI=("BORE_WI_VOL", lambda s: s.fillna(0).sum()),
        ).reset_index()

        field_daily["Cum_Oil_MMsm3"] = field_daily["Oil"].cumsum() / 1e6
        field_daily["Cum_Water_MMsm3"] = field_daily["Water"].cumsum() / 1e6
        field_daily["Cum_WI_MMsm3"] = field_daily["WI"].cumsum() / 1e6
        field_daily["Cum_Gas_Bsm3"] = field_daily["Gas"].cumsum() / 1e9  # Billion Sm3

        fig, ax1 = plt.subplots(figsize=(10, 5.5), dpi=150)

        color_oil = "#2ca02c"
        color_wat = "#1f77b4"
        color_wi = "#17becf"
        color_gas = "#ff7f0e"

        ax1.plot(field_daily["DATEPRD"], field_daily["Cum_Oil_MMsm3"], label="Cum Oil (Million Sm³)", color=color_oil, linewidth=2.2)
        ax1.plot(field_daily["DATEPRD"], field_daily["Cum_Water_MMsm3"], label="Cum Produced Water (Million Sm³)", color=color_wat, linewidth=2.0, linestyle="--")
        ax1.plot(field_daily["DATEPRD"], field_daily["Cum_WI_MMsm3"], label="Cum Water Injected (Million Sm³)", color=color_wi, linewidth=2.0, linestyle="-.")
        ax1.set_xlabel("Year", fontweight="bold")
        ax1.set_ylabel("Liquids Volume (Million Sm³)", fontweight="bold")
        ax1.set_ylim(bottom=0)

        # Secondary axis for Gas
        ax2 = ax1.twinx()
        ax2.plot(field_daily["DATEPRD"], field_daily["Cum_Gas_Bsm3"], label="Cum Gas (Billion Sm³)", color=color_gas, linewidth=1.8, linestyle=":")
        ax2.set_ylabel("Gas Volume (Billion Sm³)", color=color_gas, fontweight="bold")
        ax2.tick_params(axis="y", labelcolor=color_gas)
        ax2.set_ylim(bottom=0)

        # Combine legends
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

        ax1.xaxis.set_major_locator(mdates.YearLocator())
        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        plt.title("Volve Field Cumulative Production & Water Injection (2007–2016)", pad=14, fontweight="bold")
        fig.tight_layout()

        out_path = self.output_dir / "field_cumulative_production.png"
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

    def plot_well_oil_production_profiles(self) -> Path:
        """Plots daily oil production rate by wellbore."""
        prod_df = self.df[self.df["WELL_TYPE"] == "OP"].copy()
        wells = [w for w in prod_df.groupby("NPD_WELL_BORE_NAME")["BORE_OIL_VOL"].sum().sort_values(ascending=False).index if prod_df[prod_df["NPD_WELL_BORE_NAME"] == w]["BORE_OIL_VOL"].max() > 0]

        fig, ax = plt.subplots(figsize=(11, 6), dpi=150)
        cmap = plt.get_cmap("tab10")

        for idx, well in enumerate(wells):
            w_df = prod_df[prod_df["NPD_WELL_BORE_NAME"] == well].sort_values("DATEPRD")
            # Apply a 7-day rolling average for clean trendlines alongside light raw points
            rolling_oil = w_df["BORE_OIL_VOL"].rolling(7, min_periods=1, center=True).mean()
            ax.plot(w_df["DATEPRD"], rolling_oil, label=well, color=cmap(idx), linewidth=1.7)

        ax.set_title("Volve Wellbore Daily Oil Production Rates (7-Day Rolling Avg)", pad=14, fontweight="bold")
        ax.set_xlabel("Year", fontweight="bold")
        ax.set_ylabel("Oil Production Rate (Sm³/day)", fontweight="bold")
        ax.set_ylim(bottom=0)
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.legend(title="Wellbore", loc="upper right", frameon=True)
        fig.tight_layout()

        out_path = self.output_dir / "well_oil_production_profiles.png"
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

    def plot_water_cut_and_gor(self) -> Path:
        """Plots water cut (%) progression and Gas-Oil Ratio for primary producers."""
        primary_producers = ["15/9-F-12", "15/9-F-14", "15/9-F-11", "15/9-F-1 C"]
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True, dpi=150)

        colors = {"15/9-F-12": "#1f77b4", "15/9-F-14": "#ff7f0e", "15/9-F-11": "#2ca02c", "15/9-F-1 C": "#d62728"}

        for well in primary_producers:
            w_df = self.df[self.df["NPD_WELL_BORE_NAME"] == well].sort_values("DATEPRD")
            active = w_df[w_df["BORE_LIQ_VOL"] > 5]  # Filter out shut-in noise

            if not active.empty:
                wc_smooth = active["WATER_CUT_PCT"].rolling(14, min_periods=1, center=True).mean()
                gor_smooth = active["GOR_SM3_SM3"].rolling(14, min_periods=1, center=True).mean()

                ax1.plot(active["DATEPRD"], wc_smooth, label=well, color=colors.get(well, "gray"), linewidth=1.8)
                ax2.plot(active["DATEPRD"], gor_smooth, label=well, color=colors.get(well, "gray"), linewidth=1.8)

        ax1.set_title("Water Cut Progression (% Water in Total Liquid)", fontweight="bold")
        ax1.set_ylabel("Water Cut (%)", fontweight="bold")
        ax1.set_ylim(0, 100)
        ax1.legend(loc="upper left")

        ax2.set_title("Gas-Oil Ratio (GOR) Evolution", fontweight="bold")
        ax2.set_xlabel("Year", fontweight="bold")
        ax2.set_ylabel("GOR (Sm³/Sm³)", fontweight="bold")
        ax2.set_ylim(bottom=0)
        ax2.xaxis.set_major_locator(mdates.YearLocator())
        ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax2.legend(loc="upper left")

        fig.tight_layout()
        out_path = self.output_dir / "water_cut_and_gor_trends.png"
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

    def plot_water_injection_vs_liquids(self) -> Path:
        """Plots Cumulative Water Injected vs Cumulative Liquid Produced (Voidage Replacement)."""
        field_daily = self.df.groupby("DATEPRD").agg(
            Oil=("BORE_OIL_VOL", lambda s: s.fillna(0).sum()),
            Water=("BORE_WAT_VOL", lambda s: s.fillna(0).sum()),
            WI=("BORE_WI_VOL", lambda s: s.fillna(0).sum()),
        ).reset_index()

        field_daily["Cum_Liq_MMsm3"] = (field_daily["Oil"] + field_daily["Water"]).cumsum() / 1e6
        field_daily["Cum_WI_MMsm3"] = field_daily["WI"].cumsum() / 1e6

        fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
        ax.plot(field_daily["Cum_Liq_MMsm3"], field_daily["Cum_WI_MMsm3"], color="#1f77b4", linewidth=2.2, label="Actual Injection vs Liquid Voidage")

        # 1:1 Voidage Line
        max_val = max(field_daily["Cum_Liq_MMsm3"].max(), field_daily["Cum_WI_MMsm3"].max())
        ax.plot([0, max_val], [0, max_val], "k--", alpha=0.6, label="1:1 Balance (100% Voidage Replacement)")

        ax.set_title("Volve Field Voidage Replacement Tracking", pad=12, fontweight="bold")
        ax.set_xlabel("Cumulative Liquids Produced (Million Sm³)", fontweight="bold")
        ax.set_ylabel("Cumulative Water Injected (Million Sm³)", fontweight="bold")
        ax.legend(loc="upper left", frameon=True)
        ax.set_xlim(0, max_val * 1.05)
        ax.set_ylim(0, max_val * 1.05)
        fig.tight_layout()

        out_path = self.output_dir / "voidage_replacement_ratio.png"
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

    def generate_all(self) -> list[Path]:
        """Generates all suite plots."""
        paths = [
            self.plot_field_cumulative_production(),
            self.plot_well_oil_production_profiles(),
            self.plot_water_cut_and_gor(),
            self.plot_water_injection_vs_liquids(),
        ]
        logger.info("Generated %d figures in %s", len(paths), self.output_dir)
        return paths
