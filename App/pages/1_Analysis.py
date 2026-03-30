import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, show_chatbot, ROLE_LABELS, ROLE_COLORS
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import sys, os

st.set_page_config(page_title="📊 Analysis", layout="wide")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()
st.markdown("<style>[data-testid='stAppViewContainer']{background:linear-gradient(to right,#0f2027,#203a43,#2c5364);color:white;}h1,h2,h3{color:white;}</style>", unsafe_allow_html=True)

require_login()
_, df = load_data()
selected_month, selected_month_name, selected_user, rate, filtered_df = show_sidebar(df)

if filtered_df.empty:
    st.warning("No data for selected filters"); st.stop()

total_energy = filtered_df['energy'].sum()
avg_energy   = filtered_df['energy'].mean()
max_energy   = filtered_df['energy'].max()
score        = max(0, 100 - avg_energy * 50)
cost         = total_energy * rate
co2          = total_energy * 0.92
peak_hour    = int(filtered_df.groupby('hour')['energy'].mean().idxmax())
_tmp         = filtered_df.copy()
_tmp['z']    = (_tmp['energy'] - _tmp['energy'].mean()) / _tmp['energy'].std()
anomalies    = _tmp[_tmp['z'] > 2]
filtered_df  = _tmp

role_label = ROLE_LABELS.get(st.session_state.role, "")
show_chatbot(total_energy, cost, peak_hour, anomalies, rate, selected_month_name, role_label)

st.markdown("<h1>📊 Energy Analysis</h1>", unsafe_allow_html=True)

c1,c2,c3,c4 = st.columns(4)
c1.metric("⚡ Total Energy", f"{total_energy:.2f} kWh")
c2.metric("📊 Avg Energy",   f"{avg_energy:.3f} kWh")
c3.metric("📈 Max Usage",    f"{max_energy:.3f} kWh")
c4.metric("🌱 Efficiency",   f"{score:.1f}/100")

st.markdown("---")
if can("view_cost"):
    c5,c6 = st.columns(2)
    c5.metric("💰 Estimated Cost", f"Rs {cost:.2f}")
    c6.metric("🌍 CO2 (kg)",       f"{co2:.2f}")
else:
    st.info("🔒 Cost and CO2 restricted for your role.")

st.markdown("---")
ca, cb = st.columns(2)
with ca:
    st.subheader("📈 Energy Trend")
    st.line_chart(filtered_df['energy'])
with cb:
    st.subheader("⏱️ Hourly Usage")
    st.bar_chart(filtered_df.groupby('hour')['energy'].mean())

st.subheader("🔥 Heatmap — Day vs Hour")
pivot = filtered_df.pivot_table(values='energy', index='day', columns='hour')
fig, ax = plt.subplots(figsize=(12, 4))
sns.heatmap(pivot, cmap='coolwarm', ax=ax)
st.pyplot(fig); plt.close()

st.markdown("---")
st.subheader("📅 Weekday vs Weekend")
wk1, wk2, wk3 = st.columns(3)
weekday_avg = filtered_df[filtered_df['weekday'] < 5]['energy'].mean()
weekend_avg = filtered_df[filtered_df['weekday'] >= 5]['energy'].mean()
overall_avg = df[df['month'] == selected_month]['energy'].mean()
wk1.metric("📅 Weekday Avg", f"{weekday_avg:.3f} kWh")
wk2.metric("🏖️ Weekend Avg", f"{weekend_avg:.3f} kWh")
wk3.metric("🌍 Site Avg",    f"{overall_avg:.3f} kWh")

prev_month = df[df['month'] == selected_month - 1]['energy'].mean()
if prev_month > 0:
    growth = ((avg_energy - prev_month) / prev_month) * 100
    st.metric("📈 vs Last Month", f"{growth:+.1f}%")

if not anomalies.empty:
    st.error(f"🚨 {len(anomalies)} anomalies detected this month! Go to ⚠️ Anomaly page.")
else:
    st.success("✅ No anomalies detected this month.")
