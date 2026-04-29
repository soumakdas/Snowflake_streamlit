import streamlit as st
import pandas as pd
import numpy as np
import datetime
import time
import os

st.set_page_config(page_title="Real-Time AQI Dashboard", page_icon="🌍", layout="wide")

conn = st.connection("snowflake", ttl=os.getenv("SNOWFLAKE_CONNECTION_TTL"))
session = conn.session()

CITIES = {
    "New Delhi": {"lat": 28.61, "lon": 77.23, "base_aqi": 165},
    "Beijing": {"lat": 39.90, "lon": 116.40, "base_aqi": 120},
    "Los Angeles": {"lat": 34.05, "lon": -118.24, "base_aqi": 55},
    "London": {"lat": 51.51, "lon": -0.13, "base_aqi": 42},
    "Tokyo": {"lat": 35.68, "lon": 139.69, "base_aqi": 38},
    "Mumbai": {"lat": 19.08, "lon": 72.88, "base_aqi": 145},
    "São Paulo": {"lat": -23.55, "lon": -46.63, "base_aqi": 60},
    "Cairo": {"lat": 30.04, "lon": 31.24, "base_aqi": 130},
    "Paris": {"lat": 48.86, "lon": 2.35, "base_aqi": 35},
    "Sydney": {"lat": -33.87, "lon": 151.21, "base_aqi": 25},
    "New York": {"lat": 40.71, "lon": -74.01, "base_aqi": 50},
    "Shanghai": {"lat": 31.23, "lon": 121.47, "base_aqi": 110},
}

POLLUTANTS = ["PM2.5", "PM10", "O3", "NO2", "SO2", "CO"]

def get_aqi_category(aqi):
    if aqi <= 50:
        return "Good", "#009966"
    elif aqi <= 100:
        return "Moderate", "#ffde33"
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups", "#ff9933"
    elif aqi <= 200:
        return "Unhealthy", "#cc0033"
    elif aqi <= 300:
        return "Very Unhealthy", "#660099"
    else:
        return "Hazardous", "#7e0023"

def generate_aqi_data(city_info, seed_offset=0):
    now = datetime.datetime.now()
    seed = int(now.timestamp() / 60) + seed_offset
    rng = np.random.RandomState(seed)
    hour_factor = 1.0 + 0.3 * np.sin(now.hour * np.pi / 12)
    aqi = int(city_info["base_aqi"] * hour_factor + rng.randint(-20, 20))
    aqi = max(0, min(500, aqi))
    pollutants = {}
    for p in POLLUTANTS:
        base = aqi * rng.uniform(0.3, 1.5)
        pollutants[p] = round(max(0, base + rng.normal(0, 5)), 1)
    return aqi, pollutants

def generate_hourly_history(city_info, hours=24):
    now = datetime.datetime.now()
    data = []
    for h in range(hours, 0, -1):
        t = now - datetime.timedelta(hours=h)
        seed = int(t.timestamp() / 3600)
        rng = np.random.RandomState(seed + hash(str(city_info["base_aqi"])) % 10000)
        hour_factor = 1.0 + 0.3 * np.sin(t.hour * np.pi / 12)
        aqi = int(city_info["base_aqi"] * hour_factor + rng.randint(-25, 25))
        aqi = max(0, min(500, aqi))
        data.append({"Time": t.strftime("%H:%M"), "AQI": aqi})
    return pd.DataFrame(data)

def render_aqi_gauge(aqi, city_name):
    category, color = get_aqi_category(aqi)
    bar_pct = min(aqi / 500 * 100, 100)
    st.markdown(f"""
    <div style="background: #1e1e2f; border-radius: 16px; padding: 24px; text-align: center; border: 1px solid #333;">
        <div style="font-size: 14px; color: #aaa; text-transform: uppercase; letter-spacing: 2px;">{city_name}</div>
        <div style="font-size: 72px; font-weight: 800; color: {color}; margin: 8px 0;">{aqi}</div>
        <div style="font-size: 16px; color: {color}; font-weight: 600; margin-bottom: 12px;">{category}</div>
        <div style="background: #333; border-radius: 8px; height: 12px; overflow: hidden;">
            <div style="width: {bar_pct}%; height: 100%; background: {color}; border-radius: 8px; transition: width 0.5s;"></div>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 10px; color: #666; margin-top: 4px;">
            <span>0</span><span>100</span><span>200</span><span>300</span><span>400</span><span>500</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<style>
    .block-container {padding-top: 1rem;}
    [data-testid="stMetricValue"] {font-size: 1.1rem;}
    div[data-testid="stHorizontalBlock"] > div {padding: 0 4px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div style="text-align: center; padding: 10px 0 20px 0;">
    <h1 style="margin:0; font-size: 2.2rem;">🌍 Real-Time Air Quality Index Dashboard</h1>
    <p style="color: #888; margin-top: 4px;">Live AQI monitoring across major world cities</p>
</div>
""", unsafe_allow_html=True)

col_controls1, col_controls2, col_controls3 = st.columns([2, 2, 1])
with col_controls1:
    selected_city = st.selectbox("Select City", list(CITIES.keys()), index=0)
with col_controls2:
    compare_cities = st.multiselect("Compare With", [c for c in CITIES if c != selected_city], default=[])
with col_controls3:
    auto_refresh = st.checkbox("Auto-refresh", value=True)

if auto_refresh:
    time.sleep(0.1)
    refresh_interval = 60

city_info = CITIES[selected_city]
current_aqi, pollutant_data = generate_aqi_data(city_info)
category, color = get_aqi_category(current_aqi)

st.markdown("---")

col_gauge, col_details = st.columns([1, 2])

with col_gauge:
    render_aqi_gauge(current_aqi, selected_city)
    st.markdown(f"""
    <div style="text-align: center; margin-top: 8px; color: #666; font-size: 12px;">
        Last updated: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    </div>
    """, unsafe_allow_html=True)

with col_details:
    st.markdown("##### Pollutant Breakdown")
    pcols = st.columns(3)
    for i, (pollutant, value) in enumerate(pollutant_data.items()):
        with pcols[i % 3]:
            if pollutant == "PM2.5":
                threshold = 35
            elif pollutant == "PM10":
                threshold = 150
            elif pollutant == "O3":
                threshold = 100
            elif pollutant == "NO2":
                threshold = 100
            elif pollutant == "SO2":
                threshold = 75
            else:
                threshold = 10
            delta = round(value - threshold, 1)
            delta_label = f"{delta} vs safe limit"
            st.metric(pollutant, f"{value} µg/m³", delta=delta_label, delta_color="inverse")

    st.markdown("##### 24-Hour AQI Trend")
    history = generate_hourly_history(city_info)
    st.area_chart(history, x="Time", y="AQI", color=color, height=200)

if compare_cities:
    st.markdown("---")
    st.markdown("### City Comparison")
    comp_cols = st.columns(len(compare_cities) + 1)
    all_compare = [selected_city] + compare_cities
    comparison_data = []
    for i, city in enumerate(all_compare):
        ci = CITIES[city]
        aqi_val, _ = generate_aqi_data(ci, seed_offset=i)
        cat, clr = get_aqi_category(aqi_val)
        comparison_data.append({"City": city, "AQI": aqi_val, "Category": cat})
        with comp_cols[i]:
            render_aqi_gauge(aqi_val, city)

    st.markdown("")
    comp_df = pd.DataFrame(comparison_data)
    st.bar_chart(comp_df, x="City", y="AQI", horizontal=False, height=300)

st.markdown("---")
st.markdown("### Global AQI Overview")

map_data = []
for city, info in CITIES.items():
    aqi_val, _ = generate_aqi_data(info, seed_offset=hash(city) % 100)
    map_data.append({
        "lat": info["lat"],
        "lon": info["lon"],
        "City": city,
        "AQI": aqi_val,
    })
map_df = pd.DataFrame(map_data)

st.map(map_df, latitude="lat", longitude="lon", size=800)

overview_display = []
for _, row in map_df.iterrows():
    cat, _ = get_aqi_category(row["AQI"])
    overview_display.append({"City": row["City"], "AQI": int(row["AQI"]), "Category": cat})
overview_df = pd.DataFrame(overview_display).sort_values("AQI", ascending=False)
st.dataframe(overview_df, use_container_width=True, hide_index=True)

st.markdown("---")

st.markdown("### AQI Scale Reference")
scale_html = """
<div style="display: flex; gap: 8px; flex-wrap: wrap; justify-content: center;">
    <div style="background: #009966; color: white; padding: 8px 16px; border-radius: 8px; font-size: 13px;">0-50: Good</div>
    <div style="background: #ffde33; color: #333; padding: 8px 16px; border-radius: 8px; font-size: 13px;">51-100: Moderate</div>
    <div style="background: #ff9933; color: white; padding: 8px 16px; border-radius: 8px; font-size: 13px;">101-150: Unhealthy (Sensitive)</div>
    <div style="background: #cc0033; color: white; padding: 8px 16px; border-radius: 8px; font-size: 13px;">151-200: Unhealthy</div>
    <div style="background: #660099; color: white; padding: 8px 16px; border-radius: 8px; font-size: 13px;">201-300: Very Unhealthy</div>
    <div style="background: #7e0023; color: white; padding: 8px 16px; border-radius: 8px; font-size: 13px;">301-500: Hazardous</div>
</div>
"""
st.markdown(scale_html, unsafe_allow_html=True)

st.markdown("""
<div style="text-align: center; padding: 20px 0; color: #555; font-size: 12px;">
    Note: This dashboard uses simulated AQI data for demonstration. 
    To connect to live data, upgrade from a trial account to enable External Access Integrations 
    and use the AQICN API (api.waqi.info).
</div>
""", unsafe_allow_html=True)

if auto_refresh:
    st.rerun()
