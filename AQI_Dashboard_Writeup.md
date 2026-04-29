# Building a Real-Time Air Quality Index (AQI) Dashboard in Snowflake with Streamlit

## Overview

This write-up documents the end-to-end process of building a real-time AQI monitoring dashboard using **Streamlit in Snowflake (SiS)**. The goal was to create an interactive, visually rich dashboard that displays air quality data for 12 major world cities — complete with gauges, pollutant breakdowns, trend charts, city comparisons, and a global map.

---

## Architecture & Design Decision

### Original Plan: Live AQICN API Integration

The initial design called for real-time data from the **AQICN API** (api.waqi.info), which required three Snowflake infrastructure components:

1. **Secret** — to store the API token securely
2. **Network Rule** — to whitelist outbound traffic to `api.waqi.info`
3. **External Access Integration** — to allow the Streamlit app to make HTTP requests

### What Actually Happened

The Snowflake account is a **trial account**, which does not support External Access Integrations. The app was pivoted to use **time-seeded simulated data** that mimics realistic AQI patterns (diurnal cycles, city-specific baselines, random variance).

---

## Step 1: Snowflake Infrastructure Setup

### 1.1 — Create a Database

```sql
CREATE DATABASE IF NOT EXISTS AQI_APP_DB;
```

> **Result:** `Database AQI_APP_DB successfully created.`

### 1.2 — Create a Secret (API Token Storage)

```sql
CREATE OR REPLACE SECRET AQI_APP_DB.PUBLIC.AQICN_API_TOKEN
  TYPE = GENERIC_STRING
  SECRET_STRING = '<your-aqicn-api-token>';
```

> **Result:** `Secret AQICN_API_TOKEN successfully created.`
>
> This stores the AQICN API key securely in Snowflake. Even though we couldn't use it on a trial account, it's ready for when the account is upgraded.

### 1.3 — Create a Network Rule

```sql
CREATE OR REPLACE NETWORK RULE AQI_APP_DB.PUBLIC.AQICN_NETWORK_RULE
  MODE = EGRESS
  TYPE = HOST_PORT
  VALUE_LIST = ('api.waqi.info');
```

> **Result:** `Network rule AQICN_NETWORK_RULE is created.`
>
> This whitelists outbound HTTPS traffic to the AQICN API endpoint.

### 1.4 — Create External Access Integration (Blocked)

```sql
CREATE OR REPLACE EXTERNAL ACCESS INTEGRATION AQICN_EXTERNAL_ACCESS
  ALLOWED_NETWORK_RULES = (AQI_APP_DB.PUBLIC.AQICN_NETWORK_RULE)
  ALLOWED_AUTHENTICATION_SECRETS = (AQI_APP_DB.PUBLIC.AQICN_API_TOKEN)
  ENABLED = TRUE;
```

> **Result:** `SQL compilation error: External access is not supported for trial accounts.`
>
> This is the point where we pivoted to simulated data.

---

## Step 2: Understanding AQI Categories

The US EPA AQI scale was implemented as the core classification engine:

| AQI Range | Category                      | Color Code |
|-----------|-------------------------------|------------|
| 0–50      | Good                          | `#009966` (Green) |
| 51–100    | Moderate                      | `#ffde33` (Yellow) |
| 101–150   | Unhealthy for Sensitive Groups| `#ff9933` (Orange) |
| 151–200   | Unhealthy                     | `#cc0033` (Red) |
| 201–300   | Very Unhealthy                | `#660099` (Purple) |
| 301–500   | Hazardous                     | `#7e0023` (Maroon) |

This mapping drives the color of every gauge, chart, and indicator in the dashboard.

---

## Step 3: Data Simulation Engine

Since we couldn't call the live API, we built a deterministic simulation engine with these properties:

### City Baselines

Twelve cities were configured with realistic baseline AQI values based on known air quality patterns:

```python
CITIES = {
    "New Delhi":   {"lat": 28.61,  "lon": 77.23,   "base_aqi": 165},
    "Beijing":     {"lat": 39.90,  "lon": 116.40,  "base_aqi": 120},
    "Los Angeles": {"lat": 34.05,  "lon": -118.24, "base_aqi": 55},
    "London":      {"lat": 51.51,  "lon": -0.13,   "base_aqi": 42},
    "Tokyo":       {"lat": 35.68,  "lon": 139.69,  "base_aqi": 38},
    "Mumbai":      {"lat": 19.08,  "lon": 72.88,   "base_aqi": 145},
    "São Paulo":   {"lat": -23.55, "lon": -46.63,  "base_aqi": 60},
    "Cairo":       {"lat": 30.04,  "lon": 31.24,   "base_aqi": 130},
    "Paris":       {"lat": 48.86,  "lon": 2.35,    "base_aqi": 35},
    "Sydney":      {"lat": -33.87, "lon": 151.21,  "base_aqi": 25},
    "New York":    {"lat": 40.71,  "lon": -74.01,  "base_aqi": 50},
    "Shanghai":    {"lat": 31.23,  "lon": 121.47,  "base_aqi": 110},
}
```

### Diurnal Cycle Simulation

AQI values fluctuate by time of day using a sinusoidal function:

```python
hour_factor = 1.0 + 0.3 * np.sin(now.hour * np.pi / 12)
```

This means AQI peaks around midday and dips at night — mimicking real-world traffic and industrial patterns.

### Pollutant Breakdown

Six pollutants are generated per city: **PM2.5, PM10, O3, NO2, SO2, CO**. Each is derived from the overall AQI with random scaling, and compared against WHO safe limits.

---

## Step 4: Building the Streamlit Dashboard

### 4.1 — App Configuration

```python
st.set_page_config(
    page_title="Real-Time AQI Dashboard",
    page_icon="🌍",
    layout="wide"
)
```

Wide layout was chosen to accommodate the gauge + pollutant details side-by-side.

### 4.2 — Controls Bar

Three controls sit at the top of the dashboard:

- **City Selector** (`st.selectbox`) — Pick any of the 12 cities
- **Compare With** (`st.multiselect`) — Select multiple cities for side-by-side comparison
- **Auto-refresh** (`st.checkbox`) — Toggles automatic page refresh via `st.rerun()`

### 4.3 — AQI Gauge (Custom HTML/CSS)

The centerpiece of the dashboard is a custom-rendered AQI gauge built with raw HTML:

```python
def render_aqi_gauge(aqi, city_name):
    category, color = get_aqi_category(aqi)
    bar_pct = min(aqi / 500 * 100, 100)
    st.markdown(f"""
    <div style="background: #1e1e2f; border-radius: 16px; padding: 24px; ...">
        <div style="font-size: 72px; font-weight: 800; color: {color};">{aqi}</div>
        <div style="color: {color};">{category}</div>
        <!-- progress bar -->
        <div style="width: {bar_pct}%; background: {color};"></div>
    </div>
    """, unsafe_allow_html=True)
```

This produces a dark-themed card with:
- Large color-coded AQI number
- Category label
- Horizontal progress bar (0–500 scale)

### 4.4 — Pollutant Metrics

Uses `st.metric()` with delta indicators showing how each pollutant compares to its safe limit:

```python
st.metric("PM2.5", "87.3 µg/m³", delta="+52.3 vs safe limit", delta_color="inverse")
```

The `delta_color="inverse"` ensures that positive deltas (exceeding safe limits) show as red.

### 4.5 — 24-Hour Trend Chart

```python
history = generate_hourly_history(city_info)
st.area_chart(history, x="Time", y="AQI", color=color, height=200)
```

Renders an area chart colored to match the current AQI severity level.

### 4.6 — City Comparison Mode

When the user selects cities in the "Compare With" multiselect, the app renders:
- Side-by-side AQI gauges for each selected city
- A bar chart comparing all selected cities

### 4.7 — Global Map

```python
st.map(map_df, latitude="lat", longitude="lon", size=800)
```

All 12 cities are plotted on a world map with fixed-size markers, followed by a sortable data table ranked by AQI (worst first).

### 4.8 — AQI Scale Reference

A color-coded legend bar at the bottom provides quick reference for interpreting AQI values.

---

## Step 5: Auto-Refresh Mechanism

```python
if auto_refresh:
    time.sleep(0.1)
    # ... render everything ...
    st.rerun()
```

When the "Auto-refresh" checkbox is enabled, the app calls `st.rerun()` at the end of execution, creating a continuous refresh loop. The simulated data changes every minute (seeded by `timestamp / 60`), giving the appearance of live updates.

---

## Dashboard Features Summary

| Feature | Implementation |
|---------|---------------|
| AQI Gauge | Custom HTML/CSS with color-coded progress bar |
| Pollutant Breakdown | `st.metric()` with delta vs WHO safe limits |
| 24-Hour Trend | `st.area_chart()` with hourly simulated history |
| City Comparison | Multi-select with side-by-side gauges + bar chart |
| Global Map | `st.map()` with lat/lon for all 12 cities |
| Ranked Table | `st.dataframe()` sorted by AQI descending |
| AQI Legend | Custom HTML color-coded scale badges |
| Auto-Refresh | `st.rerun()` loop with 1-minute data rotation |

---

## Snowflake Objects Created

| Object | Type | Purpose |
|--------|------|---------|
| `AQI_APP_DB` | Database | Houses all AQI app objects |
| `AQI_APP_DB.PUBLIC.AQICN_API_TOKEN` | Secret | Stores AQICN API key |
| `AQI_APP_DB.PUBLIC.AQICN_NETWORK_RULE` | Network Rule | Whitelists api.waqi.info |

---

## Upgrading to Live Data

When the Snowflake account is upgraded from trial, the following steps complete the live integration:

1. **Create the External Access Integration** (the SQL is already prepared):
   ```sql
   CREATE OR REPLACE EXTERNAL ACCESS INTEGRATION AQICN_EXTERNAL_ACCESS
     ALLOWED_NETWORK_RULES = (AQI_APP_DB.PUBLIC.AQICN_NETWORK_RULE)
     ALLOWED_AUTHENTICATION_SECRETS = (AQI_APP_DB.PUBLIC.AQICN_API_TOKEN)
     ENABLED = TRUE;
   ```

2. **Update the Streamlit app** to replace `generate_aqi_data()` with a live API call:
   ```python
   import requests
   import _snowflake

   def fetch_live_aqi(city_name):
       token = _snowflake.get_generic_secret_string('AQICN_API_TOKEN')
       url = f"https://api.waqi.info/feed/{city_name}/?token={token}"
       resp = requests.get(url)
       data = resp.json()
       return data["data"]["aqi"], data["data"]["iaqi"]
   ```

3. **Attach the integration to the Streamlit app** via the Snowsight UI or SQL:
   ```sql
   ALTER STREAMLIT <app_name>
     SET EXTERNAL_ACCESS_INTEGRATIONS = ('AQICN_EXTERNAL_ACCESS')
     SECRETS = ('AQICN_API_TOKEN' = AQI_APP_DB.PUBLIC.AQICN_API_TOKEN);
   ```

---

## Conclusion

This project demonstrates how to build a production-quality, interactive AQI monitoring dashboard entirely within Snowflake's ecosystem using Streamlit in Snowflake. While the trial account limitation prevented live API integration, the infrastructure (secret, network rule) is pre-built and ready. The simulated data engine provides realistic, time-varying AQI patterns that showcase the full dashboard functionality — including gauges, pollutant breakdowns, trend charts, city comparisons, and a global map view.

**File:** `/Untitled/streamlit_app.py`
**Database:** `AQI_APP_DB`
**Ready for live data:** Yes (pending account upgrade)
