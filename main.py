"""Volve Field Production Analyzer - Main Entry Point.

Loads, cleans, analyzes, and visualizes production telemetry from Equinor's Volve Field dataset.
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.data_loader import DataLoader
from src.data_cleaner import DataCleaner
from src.analytics import VolveAnalytics
from src.visualizer import VolveVisualizer


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def print_terminal_report(field_summary: dict, well_summary, anomalies: list):
    """Prints a structured summary of the Volve field recovery and wells."""
    oil = field_summary["cumulative_oil"]
    gas = field_summary["cumulative_gas"]
    wat = field_summary["cumulative_produced_water"]
    wi = field_summary["cumulative_water_injected"]

    print("\n" + "=" * 70)
    print("           EQUINOR VOLVE FIELD - PRODUCTION & RESERVOIR AUDIT")
    print("=" * 70)
    print(f"Field Lifecycle:      {field_summary['start_date']} to {field_summary['end_date']} ({field_summary['duration_days']:,} days)")
    print(f"Total Daily Records:  {field_summary['total_records']:,}")
    print(f"Unique Wellbores:     {field_summary['unique_wells']}")
    print("-" * 70)
    print("FIELD CUMULATIVE RECOVERY:")
    print(f"  • Cumulative Oil:           {oil['sm3']:,.1f} Sm³  ({oil['mmbbl']:,.2f} MMbbl)")
    print(f"  • Cumulative Gas:           {gas['sm3']:,.1f} Sm³  ({gas['mmscf']:,.1f} MMscf)")
    print(f"  • Cumulative Water:         {wat['sm3']:,.1f} Sm³  ({wat['mmbbl']:,.2f} MMbbl)")
    print(f"  • Cumulative Water Injection:{wi['sm3']:,.1f} Sm³  ({wi['mmbbl']:,.2f} MMbbl)")
    print(f"  • Overall Water Cut:        {field_summary['overall_water_cut_pct']:.1f}%")
    print(f"  • Overall Gas-Oil Ratio:    {field_summary['overall_gor_sm3_sm3']:.1f} Sm³/Sm³ ({field_summary['overall_gor_scf_bbl']:.1f} scf/bbl)")
    print(f"  • Voidage Replacement (VRR): {field_summary['voidage_replacement_ratio_surface']:.3f}")
    print("-" * 70)
    print("DATA HYGIENE & ANOMALIES:")
    print(f"  • Reconciliation artifacts corrected: {len(anomalies)}")
    for a in anomalies[:5]:
        print(f"    - [{a.date}] {a.well_name} {a.column}: {a.original_value} -> {a.corrected_value} ({a.reason})")
    if len(anomalies) > 5:
        print(f"    ... and {len(anomalies) - 5} more (see reports/data_anomalies_audit.csv)")

    print("-" * 70)
    print("WELL PERFORMANCE SUMMARY:")
    display_cols = [
        "Wellbore",
        "Type",
        "Active Days",
        "Avg Uptime (%)",
        "Cum Oil (MMbbl)",
        "Water Cut (%)",
        "Peak Oil Rate (Sm3/d)",
    ]
    print(well_summary[display_cols].to_string(index=False))
    print("=" * 70 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Volve Field Production Analyzer")
    parser.add_argument("--data-dir", type=str, default="data", help="Directory containing volve-production-data.xlsx")
    parser.add_argument("--output-dir", type=str, default="output", help="Directory for exported reports and figures")
    parser.add_argument("--force-reload", action="store_true", help="Bypass CSV cache and re-read from Excel")
    parser.add_argument("--no-plots", action="store_true", help="Skip generating visual plots")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose debug logging")
    args = parser.parse_args()

    setup_logging(args.verbose)

    # 1. Load Data
    loader = DataLoader(data_dir=args.data_dir, cache_enabled=True)
    raw_df = loader.load_daily_data(force_reload=args.force_reload)

    # 2. Clean & Audit Data
    cleaner = DataCleaner()
    cleaned_df, anomalies = cleaner.clean(raw_df)

    # 3. Compute Analytics
    analytics = VolveAnalytics(cleaned_df, anomalies=anomalies)
    field_summary = analytics.compute_field_summary()
    well_summary = analytics.compute_well_summary()

    # 4. Export Reports
    report_paths = analytics.export_reports(output_dir=args.output_dir)

    # 5. Generate Visualizations
    fig_paths = []
    if not args.no_plots:
        visualizer = VolveVisualizer(cleaned_df, output_dir=args.output_dir)
        fig_paths = visualizer.generate_all()

    # 6. Terminal Display
    print_terminal_report(field_summary, well_summary, anomalies)
    print(f"Reports saved to: {Path(args.output_dir) / 'reports'}")
    if fig_paths:
        print(f"Figures saved to: {Path(args.output_dir) / 'figures'}")


if __name__ == "__main__":
    main()