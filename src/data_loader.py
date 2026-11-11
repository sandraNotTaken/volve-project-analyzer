"""Data loading and caching module for Volve Field production data."""

import logging
from pathlib import Path
import pandas as pd

logger = logging.getLogger(__name__)

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
EXCEL_FILENAME = "volve-production-data.xlsx"


class DataLoader:
    """Loads and caches Volve production data from Excel/CSV."""

    def __init__(self, data_dir: Path | str = DEFAULT_DATA_DIR, cache_enabled: bool = True):
        self.data_dir = Path(data_dir)
        self.excel_path = self.data_dir / EXCEL_FILENAME
        self.cache_dir = self.data_dir / ".cache"
        self.cache_enabled = cache_enabled

        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found at: {self.excel_path.resolve()}")

        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def load_daily_data(self, force_reload: bool = False) -> pd.DataFrame:
        """Loads daily production data with automatic CSV caching for high performance."""
        cache_file = self.cache_dir / "daily_production.csv"

        if (
            self.cache_enabled
            and not force_reload
            and cache_file.exists()
            and cache_file.stat().st_mtime >= self.excel_path.stat().st_mtime
        ):
            logger.info("Loading daily production data from cache: %s", cache_file)
            df = pd.read_csv(cache_file, parse_dates=["DATEPRD"])
            return df

        logger.info("Loading daily production data from Excel: %s", self.excel_path)
        df = pd.read_excel(self.excel_path, sheet_name="Daily Production Data")
        df["DATEPRD"] = pd.to_datetime(df["DATEPRD"])

        if self.cache_enabled:
            logger.info("Saving daily production cache: %s", cache_file)
            df.to_csv(cache_file, index=False)

        return df

    def load_monthly_data(self, force_reload: bool = False) -> pd.DataFrame:
        """Loads monthly production data with caching."""
        cache_file = self.cache_dir / "monthly_production.csv"

        if (
            self.cache_enabled
            and not force_reload
            and cache_file.exists()
            and cache_file.stat().st_mtime >= self.excel_path.stat().st_mtime
        ):
            logger.info("Loading monthly production data from cache: %s", cache_file)
            return pd.read_csv(cache_file)

        logger.info("Loading monthly production data from Excel: %s", self.excel_path)
        # Note: Row 0 in monthly data contains unit labels (Sm3), header is row 0
        df = pd.read_excel(self.excel_path, sheet_name="Monthly Production Data")

        if self.cache_enabled:
            logger.info("Saving monthly production cache: %s", cache_file)
            df.to_csv(cache_file, index=False)

        return df
