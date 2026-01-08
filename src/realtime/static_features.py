import numpy as np
import hashlib
import math
from typing import Dict, List

def get_pseudo_random(lat: float, lon: float) -> float:
    """Deterministic pseudo-random number in [0, 1] based on coords."""
    s = f"{lat:.5f},{lon:.5f}"
    h = hashlib.md5(s.encode()).hexdigest()
    return int(h, 16) / float(1 << 128)

def lookup_static_features(lat: float, lon: float) -> Dict[str, float]:
    """
    Approximate static features based on lat/lon.
    Aligned with generate_dataset.py logic (minus the random noise).
    """
    # Deterministic "random" value for consistent properties at a location
    rand_val = get_pseudo_random(lat, lon)
    
    # 1. Elevation (DEM)
    elev = 0.0
    # Himalayas (Far North)
    if lat > 28:
        elev += 3000 * (lat - 28) / 9.0 + 500
    # Northern Plains (Ganga/Brahmaputra)
    elif 23 < lat <= 28:
        # Lower Ganga vs upper
        elev += 50 + 150 * ( (lon - 75) / 15.0 if lon > 75 else 0 )
    # Deccan Plateau (Central & South)
    elif 12 < lat <= 23:
        # Plateau is inland (East of Ghats)
        if lon > 74.5:
            # Bangalore is high plateau (~900m)
            elev += 600 + 400 * ( (80 - lon) / 10.0 if lon < 80 else 0 )
        else:
            # Coastal plain
            elev = 30.0
    
    # Western Ghats - Simplified Ridge (Narrowed to avoid coast)
    if 8 < lat < 22 and 74.0 < lon < 76.5:
        # Peak around 74.8E
        dist = abs(lon - 74.8)
        elev += max(0, 1200 * (1.0 - dist/1.2))
        
    # Coastal / Plains default
    if elev < 10:
        elev = 40.0

    # 2. Landcover & Soils
    if rand_val < 0.05: landcover = 0
    elif rand_val < 0.30: landcover = 1
    elif rand_val < 0.70: landcover = 2
    elif rand_val < 0.90: landcover = 3
    else: landcover = 4

    imperv_map = {0: 0.0, 1: 0.8, 2: 0.2, 3: 0.05, 4: 0.1}
    cn_map = {0: 90, 1: 95, 2: 80, 3: 70, 4: 85}

    impervious_fraction = imperv_map[landcover]
    soil_cn = float(cn_map[landcover])
    sewer_capacity = 5 + 20 * (1 - impervious_fraction)

    # 3. Flow Accumulation
    if elev < 100: flow_accum = 0.8 + 0.2 * rand_val
    elif elev < 500: flow_accum = 0.4 + 0.2 * rand_val
    else: flow_accum = 0.1

    return {
        "dem": float(elev),
        "flow_accumulation": float(flow_accum),
        "impervious_fraction": float(impervious_fraction),
        "soil_cn": float(soil_cn),
        "sewer_capacity": float(sewer_capacity),
    }

def lookup_static_features_batch(lats: np.ndarray, lons: np.ndarray) -> Dict[str, np.ndarray]:
    """Vectorized version of lookup_static_features for high-speed grid processing."""
    n = len(lats)
    elev = np.full(n, 40.0)
    
    # Himalayas
    mask_him = lats > 28
    elev[mask_him] = 3000 * (lats[mask_him] - 28) / 9.0 + 500
    
    # Northern Plains
    mask_np = (lats > 23) & (lats <= 28)
    elev[mask_np] = 50 + 150 * np.clip((lons[mask_np] - 75) / 15.0, 0, None)
    
    # Deccan
    mask_dec = (lats > 12) & (lats <= 23)
    # Inland only
    mask_dec_inland = mask_dec & (lons > 74.5)
    elev[mask_dec_inland] = 600 + 400 * np.clip((80 - lons[mask_dec_inland]) / 10.0, 0, None)
    # Coastal only
    mask_dec_coast = mask_dec & (lons <= 74.5)
    elev[mask_dec_coast] = 30.0
    
    # Western Ghats Ridge (Vectorized curve)
    mask_wg = (lats > 8) & (lats < 22) & (lons > 74.0) & (lons < 76.5)
    # Peak at 74.8E
    wg_elev = 1200 * np.maximum(0, 1.0 - np.abs(lons[mask_wg] - 74.8) / 1.2)
    elev[mask_wg] += wg_elev
    
    # Min elev clamp
    elev = np.maximum(elev, 5.0)
    
    # Landcover approx
    rng = np.random.default_rng(seed=42)
    rand_vals = rng.random(n)
    
    landcover = np.zeros(n, dtype=int)
    landcover[rand_vals < 0.05] = 0
    landcover[(rand_vals >= 0.05) & (rand_vals < 0.30)] = 1
    landcover[(rand_vals >= 0.30) & (rand_vals < 0.70)] = 2
    landcover[(rand_vals >= 0.70) & (rand_vals < 0.90)] = 3
    landcover[rand_vals >= 0.90] = 4
    
    imperv_vals = np.array([0.0, 0.8, 0.2, 0.05, 0.1])
    cn_vals = np.array([90.0, 95.0, 80.0, 70.0, 85.0])
    
    impervious_fraction = imperv_vals[landcover]
    soil_cn = cn_vals[landcover]
    sewer_capacity = 5 + 20 * (1 - impervious_fraction)
    
    flow_accum = np.full(n, 0.1)
    flow_accum[elev < 100] = 0.8 + 0.2 * rand_vals[elev < 100]
    flow_accum[(elev >= 100) & (elev < 500)] = 0.4 + 0.2 * rand_vals[(elev >= 100) & (elev < 500)]
    
    return {
        "dem": elev,
        "flow_accumulation": flow_accum,
        "impervious_fraction": impervious_fraction,
        "soil_cn": soil_cn,
        "sewer_capacity": sewer_capacity,
    }
