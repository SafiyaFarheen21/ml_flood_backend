import json
import logging
import os
from typing import List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

RNG_SEED = 42
ROLL_WINDOWS = [1, 6, 24]


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def load_raw_dataframe() -> pd.DataFrame:
    path = os.path.join("data", "processed", "dataset.csv")
    if not os.path.exists(path):
        # Fallback to parquet
        parquet_path = path.replace(".csv", ".parquet")
        if os.path.exists(parquet_path):
            return pd.read_parquet(parquet_path)
        raise FileNotFoundError(f"Dataset file not found: {path}")
    return pd.read_csv(path)


def add_rolling_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["event_id", "x", "y", "time_step"]).reset_index(drop=True)

    def add_group_roll(group: pd.DataFrame, col: str) -> pd.DataFrame:
        for w in ROLL_WINDOWS:
            rolled = group[col].rolling(window=w, min_periods=1).sum().astype(float)
            group[f"{col}_roll{w}h"] = rolled
        return group

    for col in ["rainfall", "runoff"]:
        df = df.groupby(["event_id", "x", "y"], group_keys=False).apply(
            add_group_roll, col=col
        )

    return df


def split_events(events: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.RandomState(RNG_SEED)
    events = np.array(events)
    rng.shuffle(events)
    n = len(events)
    
    # Ensure at least 1 event per split for small datasets
    if n <= 3:
        # For very small datasets, use all for train
        return events, np.array([]), np.array([])
    elif n <= 6:
        # For small datasets, ensure at least 1 per split
        n_train = max(1, n - 2)  # Leave at least 1 for val and 1 for test
        n_val = max(1, (n - n_train) // 2)
        n_test = n - n_train - n_val
    else:
        # Standard split for larger datasets
        n_train = int(0.7 * n)
        n_val = int(0.15 * n)
        n_test = n - n_train - n_val
    
    train = events[:n_train]
    val = events[n_train : n_train + n_val] if n_val > 0 else np.array([])
    test = events[n_train + n_val :] if n_test > 0 else np.array([])
    return train, val, test


def scale_features(
    df: pd.DataFrame, feature_cols: List[str], split_col: str = "split"
) -> Tuple[pd.DataFrame, StandardScaler]:
    scaler = StandardScaler()
    train_mask = df[split_col] == "train"
    scaler.fit(df.loc[train_mask, feature_cols].values)
    df_scaled = df.copy()
    df_scaled[feature_cols] = scaler.transform(df_scaled[feature_cols].values)
    return df_scaled, scaler


def main() -> None:
    setup_logging()
    logging.info("Loading raw dataset...")
    df = load_raw_dataframe()

    logging.info("Adding rolling features...")
    df = add_rolling_features(df)

    feature_cols = [
        "rainfall",
        "runoff",
        "rainfall_roll1h",
        "rainfall_roll6h",
        "rainfall_roll24h",
        "sarima_forecast",
        "lstm_forecast",
        "dem",
        "flow_accumulation",
        "impervious_fraction",
        "soil_cn",
        "sewer_capacity",
    ]
    target_reg = "flood_depth"
    target_cls = "inundation_flag"

    events = df["event_id"].unique()
    train_e, val_e, test_e = split_events(events)

    logging.info(
        "Event splits: train=%d, val=%d, test=%d",
        len(train_e),
        len(val_e),
        len(test_e),
    )

    def map_split(eid: int) -> str:
        if len(train_e) > 0 and eid in train_e:
            return "train"
        if len(val_e) > 0 and eid in val_e:
            return "val"
        if len(test_e) > 0 and eid in test_e:
            return "test"
        # Fallback to train if somehow event not in any split
        return "train"

    df["split"] = df["event_id"].apply(map_split)

    logging.info("Scaling features based on train split...")
    df_scaled, scaler = scale_features(df, feature_cols)

    out_path = os.path.join("data", "processed", "features.csv")
    logging.info("Saving features CSV to %s", out_path)
    df_scaled.to_csv(out_path, index=False)

    os.makedirs("artifacts", exist_ok=True)
    # New, simplified scaler location as per prompt
    scaler_path = os.path.join("artifacts", "scaler.joblib")
    meta_path = os.path.join("artifacts", "feature_meta.json")

    logging.info("Saving scaler to %s", scaler_path)
    joblib.dump(
        {
            "scaler": scaler,
            "feature_cols": feature_cols,
            "target_reg": target_reg,
            "target_cls": target_cls,
        },
        scaler_path,
    )

    meta = {
        "feature_cols": feature_cols,
        "target_reg": target_reg,
        "target_cls": target_cls,
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    logging.info("ETL pipeline completed.")


if __name__ == "__main__":
    main()
