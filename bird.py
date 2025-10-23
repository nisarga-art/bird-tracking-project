import pandas as pd
import numpy as np
import os
import plotly.express as px
import plotly.graph_objects as go

# 1) Load CSV
csv_file = "C:/Users/NisargaAshwth/Downloads/files/bird tracking project/bird_migration_data.csv"
if not os.path.exists(csv_file):
    raise FileNotFoundError(f"CSV file not found: {csv_file}")

birdData = pd.read_csv(csv_file)

# 2) Safe numeric coercion
numeric_cols = [
    "Migration_Start_Month", "Migration_End_Month",
    "Flight_Distance_km", "Average_Speed_kmph",
    "Max_Altitude_m", "Min_Altitude_m",
    "Start_Latitude", "Start_Longitude",
    "End_Latitude", "End_Longitude"
]
for col in numeric_cols:
    if col in birdData.columns:
        birdData[col] = pd.to_numeric(birdData[col], errors="coerce")

# Ensure Species and Region are strings
if "Species" in birdData.columns:
    birdData["Species"] = birdData["Species"].astype(str)
else:
    raise KeyError("CSV must contain a 'Species' column.")

if "Region" in birdData.columns:
    birdData["Region"] = birdData["Region"].astype(str)

# 3) Interactive selection
available_species = list(pd.unique(birdData["Species"].dropna()))
print("Available Birds:")
for s in available_species:
    print("-", s)

user_input = input("Type bird names separated by comma (e.g., Warbler,Hawk) or 'all' (press Enter for all): ").strip()
if user_input == "" or user_input.lower() == "all":
    selected_birds = available_species
else:
    requested = [x.strip() for x in user_input.split(",") if x.strip()]
    found = [x for x in requested if x in available_species]
    unknown = [x for x in requested if x not in available_species]
    if not found:
        print("Warning: none of the requested species found — using all species instead.")
        selected_birds = available_species
    else:
        selected_birds = found
        if unknown:
            print("Note: these requested species were not found and were ignored:", ", ".join(unknown))

# Region filter
available_regions = list(pd.unique(birdData["Region"].dropna()))
print("\nAvailable Regions:", ", ".join(available_regions) if available_regions else "None")
region_input = input("Filter by region (or type 'all' / press Enter for all): ").strip()
if region_input == "" or region_input.lower() == "all":
    selected_region = None
else:
    if region_input in available_regions:
        selected_region = region_input
    else:
        print("Warning: region not found — ignoring region filter.")
        selected_region = None

# Apply filters safely
filtered = birdData[birdData["Species"].isin(selected_birds)].copy()
if selected_region:
    filtered = filtered[filtered["Region"] == selected_region].copy()

if filtered.empty:
    print("Warning: No rows after applying your filters. Proceeding with the full dataset instead.")
    filtered = birdData.copy()

# 4) Helper functions
def month_sequence_inclusive(start_m: int, end_m: int):
    if end_m >= start_m:
        return list(range(start_m, end_m + 1))
    return list(range(start_m, 13)) + list(range(1, end_m + 1))

def clean_months(row):
    sm = row.get("Migration_Start_Month", np.nan)
    em = row.get("Migration_End_Month", np.nan)

    if pd.isna(sm) and pd.isna(em):
        return None
    if pd.isna(sm) and not pd.isna(em):
        sm = em
    if pd.isna(em) and not pd.isna(sm):
        em = sm

    try:
        sm_i = int(round(float(sm)))
        em_i = int(round(float(em)))
    except Exception:
        return None

    sm_i = max(1, min(12, sm_i))
    em_i = max(1, min(12, em_i))
    return sm_i, em_i

def resolve_coords(row):
    s_lat = row.get("Start_Latitude", np.nan)
    s_lon = row.get("Start_Longitude", np.nan)
    e_lat = row.get("End_Latitude", np.nan)
    e_lon = row.get("End_Longitude", np.nan)

    has_start = not (pd.isna(s_lat) or pd.isna(s_lon))
    has_end = not (pd.isna(e_lat) or pd.isna(e_lon))

    if not has_start and not has_end:
        return None
    if not has_start:
        return float(e_lat), float(e_lon), float(e_lat), float(e_lon)
    if not has_end:
        return float(s_lat), float(s_lon), float(s_lat), float(s_lon)
    return float(s_lat), float(s_lon), float(e_lat), float(e_lon)

# 5) Build animation frames
all_frames = []
static_points = []
skipped_no_coords = 0
skipped_no_months = 0

for _, row in filtered.iterrows():
    coords = resolve_coords(row)
    if coords is None:
        skipped_no_coords += 1
        continue
    start_lat, start_lon, end_lat, end_lon = coords

    months_tuple = clean_months(row)
    if months_tuple is None:
        static_points.append({
            "Species": row["Species"],
            "Lat": start_lat,
            "Lon": start_lon,
            "Start_Lat": start_lat,
            "Start_Lon": start_lon,
            "End_Lat": end_lat,
            "End_Lon": end_lon,
            "Flight_Distance_km": row.get("Flight_Distance_km", np.nan),
            "Average_Speed_kmph": row.get("Average_Speed_kmph", np.nan),
            "Max_Altitude_m": row.get("Max_Altitude_m", np.nan),
            "Min_Altitude_m": row.get("Min_Altitude_m", np.nan),
        })
        skipped_no_months += 1
        continue

    start_month, end_month = months_tuple
    months = month_sequence_inclusive(start_month, end_month)
    lats = np.linspace(start_lat, end_lat, len(months))
    lons = np.linspace(start_lon, end_lon, len(months))

    for m, lat, lon in zip(months, lats, lons):
        all_frames.append({
            "Species": row["Species"],
            "Month": int(m),
            "Lat": float(lat),
            "Lon": float(lon),
            "Start_Lat": float(start_lat),
            "Start_Lon": float(start_lon),
            "End_Lat": float(end_lat),
            "End_Lon": float(end_lon),
            "Flight_Distance_km": row.get("Flight_Distance_km", np.nan),
            "Average_Speed_kmph": row.get("Average_Speed_kmph", np.nan),
            "Max_Altitude_m": row.get("Max_Altitude_m", np.nan),
            "Min_Altitude_m": row.get("Min_Altitude_m", np.nan),
        })

if skipped_no_coords > 0:
    print(f"Note: skipped {skipped_no_coords} row(s) because both start & end coordinates were missing.")
if skipped_no_months > 0:
    print(f"Note: {skipped_no_months} row(s) had no migration months; they will appear as static points (fallback).")

# 6) Plot generation
if all_frames:
    anim_df = pd.DataFrame(all_frames)
    anim_df = anim_df.sort_values(["Month"])

    fig = px.scatter_mapbox(
        anim_df,
        lat="Lat",
        lon="Lon",
        hover_name="Species",
        color="Species",
        size="Average_Speed_kmph",
        size_max=15,
        animation_frame="Month",
        zoom=1,
        height=700,
        title="Animated Bird Migration by Month"
    )

    species_groups = anim_df.groupby("Species", sort=False)
    for sp, group in species_groups:
        first = group.iloc[0]
        fig.add_trace(go.Scattermapbox(
            lat=[first["Start_Lat"], first["End_Lat"]],
            lon=[first["Start_Lon"], first["End_Lon"]],
            mode="lines",
            line=dict(width=2),
            name=f"{sp} Path",
            showlegend=True
        ))

    fig.update_layout(mapbox_style="open-street-map", mapbox=dict(center=dict(lat=20, lon=0)))
    fig.show()

else:
    print("No migration-month data available to animate. Showing a static map of start locations (fallback).")

    if static_points:
        static_df = pd.DataFrame(static_points)
    else:
        rows = []
        for _, row in filtered.iterrows():
            coords = resolve_coords(row)
            if coords is None:
                continue
            s_lat, s_lon, e_lat, e_lon = coords
            rows.append({
                "Species": row["Species"],
                "Lat": s_lat,
                "Lon": s_lon,
                "Start_Lat": s_lat,
                "Start_Lon": s_lon,
                "End_Lat": e_lat,
                "End_Lon": e_lon,
                "Flight_Distance_km": row.get("Flight_Distance_km", np.nan),
                "Average_Speed_kmph": row.get("Average_Speed_kmph", np.nan),
                "Max_Altitude_m": row.get("Max_Altitude_m", np.nan),
            })
        static_df = pd.DataFrame(rows)

    if static_df.empty:
        print("No coordinates available to plot maps. Skipping map/heatmap/scatter plots.")
    else:
        static_fig = px.scatter_mapbox(
            static_df,
            lat="Lat",
            lon="Lon",
            hover_name="Species",
            color="Species",
            size="Average_Speed_kmph" if "Average_Speed_kmph" in static_df.columns else None,
            size_max=15,
            zoom=1,
            height=700,
            title="Static Bird Locations (no month data)"
        )

        for _, r in static_df.iterrows():
            if not (pd.isna(r["Start_Lat"]) or pd.isna(r["End_Lat"])):
                static_fig.add_trace(go.Scattermapbox(
                    lat=[r["Start_Lat"], r["End_Lat"]],
                    lon=[r["Start_Lon"], r["End_Lon"]],
                    mode="lines",
                    line=dict(width=2),
                    name=f"{r['Species']} Path",
                    showlegend=False
                ))
        static_fig.update_layout(mapbox_style="open-street-map", mapbox=dict(center=dict(lat=20, lon=0)))
        static_fig.show()

# 7) Heatmap
heat_rows = []
for _, row in filtered.iterrows():
    coords = resolve_coords(row)
    if coords is None:
        continue
    start_lat, start_lon, _, _ = coords
    heat_rows.append({
        "Lat": start_lat,
        "Lon": start_lon,
        "Flight_Distance_km": row.get("Flight_Distance_km", np.nan)
    })
heat_df = pd.DataFrame(heat_rows)

if not heat_df.empty:
    heatmap_fig = px.density_mapbox(
        heat_df,
        lat="Lat",
        lon="Lon",
        z="Flight_Distance_km" if "Flight_Distance_km" in heat_df.columns else None,
        radius=15,
        center=dict(lat=20, lon=0),
        zoom=1,
        mapbox_style="open-street-map",
        title="Migration Density Heatmap"
    )
    heatmap_fig.show()
else:
    print("Skipping heatmap: no coordinates available.")

# 8) Scatter plot
if "Average_Speed_kmph" in filtered.columns and "Max_Altitude_m" in filtered.columns:
    sdf = filtered.dropna(subset=["Average_Speed_kmph", "Max_Altitude_m"], how="any")
    if not sdf.empty:
        scatter_fig = px.scatter(
            sdf,
            x="Average_Speed_kmph",
            y="Max_Altitude_m",
            size="Flight_Distance_km" if "Flight_Distance_km" in sdf.columns else None,
            color="Species",
            hover_name="Species",
            title="Bird Speed vs Max Altitude"
        )
        scatter_fig.show()
    else:
        print("Skipping Speed vs Altitude scatter: not enough numeric rows.")
else:
    print("Skipping Speed vs Altitude scatter: required columns missing.")

# 9) Summary statistics
try:
    summary = filtered.groupby("Species", dropna=True).agg(
        Total_Distance_km=("Flight_Distance_km", "sum"),
        Avg_Speed_kmph=("Average_Speed_kmph", "mean"),
        Max_Altitude_m=("Max_Altitude_m", "max"),
        Min_Altitude_m=("Min_Altitude_m", "min")
    ).reset_index()
    print("\n--- Summary Statistics ---")
    print(summary)
except Exception as e:
    print("Could not compute summary statistics:", str(e))   