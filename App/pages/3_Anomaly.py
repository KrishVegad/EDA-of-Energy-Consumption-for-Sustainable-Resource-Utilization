import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, show_chatbot, ROLE_LABELS
import matplotlib.pyplot as plt

st.set_page_config(page_title="⚠️ Anomaly", layout="wide")
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()

st.markdown("<style>[data-testid='stAppViewContainer']{background:linear-gradient(to right,#0f2027,#203a43,#2c5364);color:white;}</style>", unsafe_allow_html=True)

require_login()
_, df = load_data()
selected_month, selected_month_name, selected_user, rate, filtered_df = show_sidebar(df)

if filtered_df.empty:
    st.warning("No data for selected filters"); st.stop()

total_energy = filtered_df['energy'].sum()
avg_energy   = filtered_df['energy'].mean()
cost         = total_energy * rate
peak_hour    = int(filtered_df.groupby('hour')['energy'].mean().idxmax())
_tmp         = filtered_df.copy()
_tmp['z']    = (_tmp['energy'] - _tmp['energy'].mean()) / _tmp['energy'].std()
anomalies    = _tmp[_tmp['z'] > 2]
filtered_df  = _tmp

role_label = ROLE_LABELS.get(st.session_state.role, "")
show_chatbot(total_energy, cost, peak_hour, anomalies, rate, selected_month_name, role_label)

st.markdown("<h1>⚠️ Anomaly Detection</h1>", unsafe_allow_html=True)

if not can("view_anomaly"):
    locked_message("Anomaly Detection"); st.stop()

# KPIs
a1, a2, a3, a4 = st.columns(4)
a1.metric("🔍 Anomalies Found",   len(anomalies))
a2.metric("📊 Avg Energy",        f"{avg_energy:.3f} kWh")
a3.metric("📈 Max Energy",        f"{filtered_df['energy'].max():.3f} kWh")
a4.metric("⚡ Peak Hour",          f"{peak_hour}:00")

st.markdown("---")

if not anomalies.empty:
    st.error(f"🚨 {len(anomalies)} anomalies detected in {selected_month_name}!")

    # Scatter chart
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.scatter(filtered_df.index, filtered_df['energy'],
               color='#3498db', s=8, alpha=0.6, label='Normal')
    ax.scatter(anomalies.index, anomalies['energy'],
               color='#e74c3c', s=50, zorder=5, label=f'Anomaly ({len(anomalies)})')
    ax.axhline(filtered_df['energy'].mean() + 2*filtered_df['energy'].std(),
               color='#f39c12', linestyle='--', alpha=0.6, label='2σ threshold')
    ax.set_xlabel("Reading Index"); ax.set_ylabel("kWh")
    ax.set_title(f"Anomaly Detection — {selected_month_name}")
    ax.legend(); ax.grid(True, alpha=0.2)
    st.pyplot(fig); plt.close()

    # Anomaly table
    st.subheader("📋 Anomaly Details")
    display_anom = anomalies[['hour','day','energy','z']].copy()
    display_anom.columns = ['Hour','Day','Energy (kWh)','Z-Score']
    display_anom['Severity'] = display_anom['Z-Score'].apply(
        lambda z: "🔴 Critical" if z>3 else "🟡 High" if z>2.5 else "🟠 Medium"
    )
    if can("view_cost"):
        display_anom['Extra Cost (Rs)'] = (
            (display_anom['Energy (kWh)'] - avg_energy) * rate
        ).round(2)
    st.dataframe(display_anom.round(3), use_container_width=True, hide_index=True)

    st.warning("""
    **⚠️ Possible Reasons:**
    - AC or HVAC unit left running overnight
    - Faulty appliance drawing extra current
    - Peak hour equipment overload
    - Data sensor error or power surge
    """)

    if can("view_cost"):
        extra_kwh  = anomalies['energy'].sum() - avg_energy * len(anomalies)
        extra_cost = extra_kwh * rate
        st.error(f"💰 Estimated extra cost from anomalies: **Rs {extra_cost:.2f}**")
else:
    st.success(f"✅ No anomalies detected in {selected_month_name}. Consumption pattern looks normal!")

st.markdown("---")
st.subheader("📊 Hourly Pattern Analysis")
st.info(f"⚡ Peak usage hour: **{peak_hour}:00**")
if peak_hour in range(18, 22):
    st.warning("💡 Peak hour is in 18:00–22:00 danger zone. Shift heavy loads to mornings.")
if avg_energy > 0.5:
    st.warning("⚠️ Average consumption is HIGH. Consider energy audit.")
else:
    st.success("✅ Average consumption is within normal range.")
