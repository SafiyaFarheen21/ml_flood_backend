"""
One-time huge dataset generator wrapper.

This script generates large synthetic flood datasets using the core generation
functionality. It supports writing to Parquet or Zarr format based on size.
"""

import argparse
import logging
import os
from pathlib import Path

import pandas as pd

from src.generation.generate_dataset import generate_all, setup_logging


def main() -> None:
    setup_logging()
    parser = argparse.ArgumentParser(
        description="Generate huge synthetic flood dataset"
    )
    parser.add_argument("--grid", type=int, default=100, help="Grid size (n x n)")
    parser.add_argument("--events", type=int, default=1000, help="Number of events")
    parser.add_argument(
        "--out-root",
        type=str,
        default="data/processed",
        help="Output root directory",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing huge_dataset.parquet if it exists",
    )
    parser.add_argument("--min-duration", type=int, default=6)
    parser.add_argument("--max-duration", type=int, default=48)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    out_dir = Path(args.out_root)
    out_dir.mkdir(parents=True, exist_ok=True)

    parquet_path = out_dir / "huge_dataset.parquet"
    zarr_path = out_dir / "huge_dataset.zarr"

    if parquet_path.exists() and not args.force:
        logging.warning(
            "huge_dataset.parquet already exists at %s. Use --force to overwrite.",
            parquet_path,
        )
        return

    if zarr_path.exists() and not args.force:
        logging.warning(
            "huge_dataset.zarr already exists at %s. Use --force to overwrite.",
            zarr_path,
        )
        return

    logging.info(
        "Generating huge dataset: grid=%d, events=%d (this may take a while)...",
        args.grid,
        args.events,
    )

    df = generate_all(
        grid=args.grid,
        events=args.events,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
        seed=args.seed,
    )

    # Estimate size to decide format
    estimated_size_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
    logging.info("Generated dataset: %d rows, estimated size: %.2f MB", len(df), estimated_size_mb)

    # Use Zarr for very large datasets (>500MB), Parquet otherwise
    if estimated_size_mb > 500:
        logging.info("Dataset is large, saving as Zarr to %s", zarr_path)
        if zarr_path.exists():
            import shutil
            shutil.rmtree(zarr_path)
        try:
            import xarray as xr
            ds = df.set_index(["event_id", "time_step", "y", "x"]).to_xarray()
            ds.to_zarr(str(zarr_path), mode="w")
            logging.info("Saved to Zarr: %s", zarr_path)
        except ImportError:
            logging.warning("xarray not available, falling back to Parquet")
            df.to_parquet(parquet_path, index=False)
            logging.info("Saved to Parquet: %s", parquet_path)
    else:
        logging.info("Saving as Parquet to %s", parquet_path)
        df.to_parquet(parquet_path, index=False)
        logging.info("Saved to Parquet: %s", parquet_path)

    logging.info("Huge dataset generation complete.")


if __name__ == "__main__":
    main()

