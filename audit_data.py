import pandas as pd
import numpy as np

df = pd.read_csv('data/processed/dataset.csv')
print("Dataset Shape:", df.shape)
print("\nColumns:", df.columns.tolist())

print("\nFlood Depth Stats:")
print(df['flood_depth'].describe())

print("\nInundation Flag Distribution:")
print(df['inundation_flag'].value_counts(normalize=True))

# Check some regions
print("\nAssam Region (Approx Lat > 24, Lon > 90):")
print(df[(df['lat'] > 24) & (df['lon'] > 90)]['flood_depth'].mean())

print("\nBangalore Region (Approx Lat 12.9, Lon 77.5):")
# Find nearest point
df['dist'] = np.sqrt((df['lat'] - 12.9)**2 + (df['lon'] - 77.5)**2)
print(df.nsmallest(5, 'dist')[['lat', 'lon', 'dem', 'flood_depth', 'inundation_flag']])
