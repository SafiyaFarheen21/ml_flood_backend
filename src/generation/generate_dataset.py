import argparse
import json
import logging
import os
from dataclasses import dataclass
from typing import Tuple

import numpy as np
import pandas as pd

RNG_SEED = 42

# India & surrounding flood-prone areas
BBOX = {
    "lat_min": 8.0,
    "lat_max": 37.0,
    "lon_min": 68.0,
    "lon_max": 97.0,
}


@dataclass
class GridConfig:
    size: int
    events: int
    min_duration: int
    max_duration: int
    seed: int = RNG_SEED


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def generate_lat_lon_grid(n: int) -> Tuple[np.ndarray, np.ndarray]:
    """Generate n x n grid of latitude and longitude."""
    lat = np.linspace(BBOX["lat_min"], BBOX["lat_max"], n)
    lon = np.linspace(BBOX["lon_min"], BBOX["lon_max"], n)
    return lat, lon


def is_land_approx(lat: float, lon: float) -> bool:
    """
    Refined land-sea mask for India region (BBOX).
    Returns True if point is likely on land, False if ocean.
    """
    # Simple rectangular exclusions for deep ocean
    # Arabian Sea (West)
    if lon < 72.0 and lat < 22.0:
        return False
    # Bay of Bengal (East)
    if lon > 85.0 and lat < 20.0:
        if not (lat > 18 and lon < 87): # Keep Odisha coast
            return False
    # Deep South
    if lat < 8.2: 
        return False
    # Andaman/Nicobar rough area
    if lat < 14 and lon > 92:
        return False
    
    # Simple peninsula shape approximation
    # If lat is low, lon must be in a narrower range
    if lat < 15:
        if lon < 73.5 or lon > 83.0:
            return False
    if lat < 12:
        if lon < 75.0 or lon > 80.0:
            return False

    return True


def generate_dem(n: int, lat_grid: np.ndarray, lon_grid: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """
    Generate realistic DEM based on India's geography.
    Himalayas in North (high), Deccan Plateau (medium), Coastal (low).
    """
    dem = np.zeros((n, n))
    
    for i in range(n):
        for j in range(n):
            lat = lat_grid[i]
            lon = lon_grid[j]
            
            # Base elevation
            elev = 0.0
            
            # 1. Himalayas (Far North)
            if lat > 28:
                elev += 3000 * (lat - 28) / 9.0 + 500
            
            # 2. Northern Plains (Ganga/Brahmaputra)
            elif 23 < lat <= 28:
                # Lower Ganga is lower than upper
                elev += 50 + 150 * ( (lon - 75) / 15.0 if lon > 75 else 0 )
            
            # 3. Deccan Plateau (Central & South)
            elif 12 < lat <= 23:
                # Plateau is inland
                if lon > 74.5:
                    elev += 600 + 400 * ( (80 - lon) / 10.0 if lon < 80 else 0 )
                else:
                    elev = 30.0
                
            # 4. Western Ghats (sharp rise on the western edge)
            if 8 < lat < 22 and 74.0 < lon < 76.5:
                # Peak around 74.8E
                dist = abs(lon - 74.8)
                elev += max(0, 1200 * (1.0 - dist/1.2))
                
            # Coastal / Deep South / Plains
            if elev < 10:
                elev = 40 + rng.normal(0, 10)
            
            # Noise
            elev += rng.normal(0, 15)
            
            dem[i, j] = max(5.0, elev)
            
    return dem


def approximate_flow_accumulation(dem: np.ndarray) -> np.ndarray:
    """Simple flow accumulation based on inverted elevation."""
    dem_norm = (dem - dem.min()) / (dem.max() - dem.min() + 1e-6)
    inv = 1.0 - dem_norm
    kernel = np.array(
        [[0.05, 0.1, 0.05], [0.1, 0.4, 0.1], [0.05, 0.1, 0.05]],
        dtype=float,
    )
    padded = np.pad(inv, 1, mode="edge")
    acc = np.zeros_like(inv)
    for i in range(inv.shape[0]):
        for j in range(inv.shape[1]):
            window = padded[i : i + 3, j : j + 3]
            acc[i, j] = np.sum(window * kernel)
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    return acc


def generate_landcover_and_soils(n: int, rng: np.random.Generator):
    classes = np.array([0, 1, 2, 3, 4])
    probs = np.array([0.05, 0.25, 0.4, 0.2, 0.1])
    landcover = rng.choice(classes, size=(n, n), p=probs)

    imperv_map = {0: 0.0, 1: 0.8, 2: 0.2, 3: 0.05, 4: 0.1}
    impervious = np.vectorize(imperv_map.get)(landcover)

    # Higher CN for urban (1) and clay checks
    cn_map = {0: 90, 1: 95, 2: 80, 3: 70, 4: 85}
    soil_cn = np.vectorize(cn_map.get)(landcover).astype(float)

    sewer_capacity = 5 + 20 * (1 - impervious)
    return landcover, impervious, soil_cn, sewer_capacity


def scs_runoff(p: np.ndarray, cn: np.ndarray) -> np.ndarray:
    s = (25400.0 / (cn + 1e-6)) - 254.0
    ia = 0.2 * s
    excess = np.maximum(0.0, p - ia)
    q = (excess**2) / (p + 0.8 * s + 1e-6)
    q[np.isnan(q)] = 0.0
    q[np.isinf(q)] = 0.0
    return np.maximum(q, 0.0)


def generate_storm_rainfall(
    n: int, duration: int, lat_grid: np.ndarray, lon_grid: np.ndarray, rng: np.random.Generator
) -> np.ndarray:
    """
    Generate spatiotemporal rainfall. 
    Bias intensity towards Northeast and West Coast (Monsoon patterns).
    """
    # Base intensity map
    base_intensity = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            lat = lat_grid[i]
            lon = lon_grid[j]
            
            val = 15.0
            # Higher rain in Northeast (Assam/Brahmaputra)
            if lat > 24 and lon > 88:
                val += 40
            # Higher rain in West Coast (Kerala/Konkan)
            if 8 < lat < 20 and 73 < lon < 77:
                val += 35
            # Bihar/Eastern UP (Northern Plains)
            if 24 < lat < 28 and 80 < lon < 88:
                val += 25
            # Odisha/Coastal Bengal
            if 18 < lat < 23 and 84 < lon < 89:
                val += 30
                
            base_intensity[i, j] = val

    # Temporal pattern
    t = np.arange(duration)
    # Peak somewhere in the middle
    center = rng.integers(duration // 4, 3 * duration // 4 + 1)
    width = max(1, duration // 4)
    temporal = np.exp(-0.5 * ((t - center) / width) ** 2)
    temporal /= temporal.max() + 1e-6

    rainfall = np.zeros((duration, n, n), dtype=float)
    for k in range(duration):
        # Spatially correlated noise
        noise = rng.normal(0, 0.2, size=(n, n))
        field = base_intensity * (1 + noise)
        field = np.clip(field, 0.0, None)
        rainfall[k] = field * temporal[k] * rng.uniform(0.8, 1.2)

    return rainfall


def simulate_event(
    cfg: GridConfig,
    dem: np.ndarray,
    flow_acc: np.ndarray,
    landcover: np.ndarray,
    impervious: np.ndarray,
    soil_cn: np.ndarray,
    sewer_capacity: np.ndarray,
    lat_grid: np.ndarray,
    lon_grid: np.ndarray,
    event_id: int,
    rng: np.random.Generator,
) -> pd.DataFrame:
    duration = int(rng.integers(cfg.min_duration, cfg.max_duration + 1))
    
    # Generate rainfall
    rainfall = generate_storm_rainfall(cfg.size, duration, lat_grid, lon_grid, rng)

    runoff = np.zeros_like(rainfall)
    for t in range(duration):
        runoff[t] = scs_runoff(rainfall[t], soil_cn)

    cum_runoff = np.cumsum(runoff, axis=0)
    drainage_factor = np.clip(
        sewer_capacity / (sewer_capacity.max() + 1e-6),
        0.1,
        1.0,
    )

    depth = np.zeros_like(cum_runoff)
    for t in range(duration):
        # Base runoff influenced by imperviousness
        base = cum_runoff[t] * (1.0 - 0.5 * impervious)
        
        # Flow accumulation is critical: high accumulation = river valleys
        # Elev impact: exponential decay with elevation height
        # Ganga/Assam are < 100m. Bangalore is > 800m.
        
        # Normalize dem roughly 0-2000 for the factor
        dem_norm = np.clip(dem / 2000.0, 0, 1)
        dem_risk_penalty = np.exp(-4.0 * dem_norm) # Sharp decay for high elev
        
        # Flow accumulation bonus for floodplains
        routed = base * (0.2 + 8.0 * flow_acc)
        
        d = routed * dem_risk_penalty / (1.0 + drainage_factor)
        depth[t] = d

    # Scale depth generally to meters
    depth *= 0.1
    
    # Mask out ocean
    for i in range(cfg.size):
        for j in range(cfg.size):
            if not is_land_approx(lat_grid[i], lon_grid[j]):
                depth[:, i, j] = 0.0
                rainfall[:, i, j] = 0.0
                runoff[:, i, j] = 0.0

    inundation_flag = (depth > 0.5).astype(int) # Standard threshold

    xs = np.arange(cfg.size)
    ys = np.arange(cfg.size)
    xx, yy = np.meshgrid(xs, ys, indexing="xy")

    records = []
    # Subsample to avoid massive datasets? No, keep full grid for training but maybe stride time?
    # Keep full resolution for now, it's synthetic.
    
    for t in range(duration):
        # Optimization: Flatten arrays to speed up record creation?
        # For clarity/safety keeping loops or using vector operations next time.
        # Let's vectorize this construction partially
        
        frame_rain = rainfall[t].ravel()
        frame_runoff = runoff[t].ravel()
        frame_depth = depth[t].ravel()
        frame_flag = inundation_flag[t].ravel()
        
        # Vectorized dataframe creation per timestep
        df_t = pd.DataFrame({
            "event_id": event_id,
            "time_step": t,
            "x": xx.ravel(),
            "y": yy.ravel(),
            "rainfall": frame_rain,
            "runoff": frame_runoff,
            "flood_depth": frame_depth,
            "inundation_flag": frame_flag,
        })
        
        # Filter out ocean points to reduce dataset size?
        # NO, we need grid structure for CNNs if used (though we use XGBoost).
        # Actually, if we filter rows, XGBoost is fine. But let's keep them for grid visualization consistency.
        records.append(df_t)

    return pd.concat(records, ignore_index=True)


def generate_all(
    grid: int,
    events: int,
    min_duration: int = 6,
    max_duration: int = 24,
    seed: int = RNG_SEED,
    out_path: str | None = None,
) -> pd.DataFrame:
    """
    Generate synthetic flood dataset with given parameters.
    """
    cfg = GridConfig(
        size=grid,
        events=events,
        min_duration=min_duration,
        max_duration=max_duration,
        seed=seed,
    )

    rng = np.random.default_rng(cfg.seed)

    logging.info("Generating static grid attributes for India region...")
    lat, lon = generate_lat_lon_grid(cfg.size)
    
    # Create 2D mesh of lat/lon
    # Note: meshgrid indexing 'xy' means:
    # x corresponds to columns (lon), y corresponds to rows (lat)
    # usually lat is y axis, lon is x axis.
    # We generated 1D lat and lon arrays.
    
    # Let's be careful. generate_lat_lon_grid returns 1D arrays of size N.
    # To map to (N, N) grid where loop is i, j:
    # We assign grid[i, j] -> lat[i], lon[j]
    
    lat_grid = lat # size N
    lon_grid = lon # size N
    
    dem = generate_dem(cfg.size, lat_grid, lon_grid, rng)
    flow_acc = approximate_flow_accumulation(dem)
    landcover, impervious, soil_cn, sewer_capacity = generate_landcover_and_soils(
        cfg.size, rng
    )

    xs = np.arange(cfg.size)
    ys = np.arange(cfg.size)
    xx, yy = np.meshgrid(xs, ys, indexing="xy")
    
    # Construct base grid DataFrame
    # Note: xx, yy are indices.
    # lat corresponds to y index (rows), lon to x index (cols).
    
    # Create 2D lat/lon maps for the dataframe
    lat_2d = np.zeros((cfg.size, cfg.size))
    lon_2d = np.zeros((cfg.size, cfg.size))
    is_land_2d = np.zeros((cfg.size, cfg.size), dtype=int)
    
    for i in range(cfg.size):
        for j in range(cfg.size):
            lat_2d[i, j] = lat_grid[i]
            lon_2d[i, j] = lon_grid[j]
            is_land_2d[i, j] = 1 if is_land_approx(lat_grid[i], lon_grid[j]) else 0
            
            # Mask DEM/Flow etc for ocean
            if is_land_2d[i, j] == 0:
                dem[i, j] = 0
                flow_acc[i, j] = 0
                landcover[i, j] = 0
                impervious[i, j] = 0
                soil_cn[i, j] = 0
                sewer_capacity[i, j] = 0

    base_grid = pd.DataFrame({
        "x": xx.ravel(), 
        "y": yy.ravel(),
        "lat": lat_2d.ravel(),
        "lon": lon_2d.ravel(),
        "is_land": is_land_2d.ravel(),
        "dem": dem.ravel(),
        "flow_accumulation": flow_acc.ravel(),
        "landcover": landcover.ravel(),
        "impervious_fraction": impervious.ravel(),
        "soil_cn": soil_cn.ravel(),
        "sewer_capacity": sewer_capacity.ravel()
    })

    logging.info("Simulating events...")
    all_events = []
    for event_id in range(cfg.events):
        if (event_id + 1) % 10 == 0:
            logging.info("Simulating event %d/%d", event_id + 1, cfg.events)
        
        df_event = simulate_event(
            cfg,
            dem,
            flow_acc,
            landcover,
            impervious,
            soil_cn,
            sewer_capacity,
            lat_grid,
            lon_grid,
            event_id=event_id,
            rng=rng,
        )
        # Merge static features
        df_merged = df_event.merge(base_grid, on=["x", "y"], how="left")
        
        # Filter out ocean rows to save space?
        # Yes, let's remove non-land rows to keep dataset clean and relevant
        df_merged = df_merged[df_merged["is_land"] == 1].copy()
        
        all_events.append(df_merged)

    full_df = pd.concat(all_events, ignore_index=True)
    return full_df


def main() -> None:
    setup_logging()
    parser = argparse.ArgumentParser(description="Synthetic flood dataset generator")
    parser.add_argument("--grid", type=int, default=20)
    parser.add_argument("--events", type=int, default=4)
    parser.add_argument("--min-duration", type=int, default=6)
    parser.add_argument("--max-duration", type=int, default=24)
    parser.add_argument("--seed", type=int, default=RNG_SEED)
    args = parser.parse_args()

    data_dir = os.path.join("data", "processed")
    os.makedirs(data_dir, exist_ok=True)

    full_df = generate_all(
        grid=args.grid,
        events=args.events,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
        seed=args.seed,
    )

    csv_path = os.path.join(data_dir, "dataset.csv")
    summary_path = os.path.join(data_dir, "summary.json")

    logging.info("Saving CSV dataset to %s", csv_path)
    full_df.to_csv(csv_path, index=False)

    logging.info("Writing summary JSON...")
    summary = {
        "grid_size": args.grid,
        "num_events": args.events,
        "min_duration": args.min_duration,
        "max_duration": args.max_duration,
        "seed": args.seed,
        "num_rows": int(len(full_df)),
        "columns": list(full_df.columns),
        "format": "csv"
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logging.info("Done. Summary written to %s", summary_path)


if __name__ == "__main__":
    main()
