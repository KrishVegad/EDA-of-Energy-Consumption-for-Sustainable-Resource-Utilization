import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, show_chatbot, ROLE_LABELS
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="🔮 Prediction", layout="wide")
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()

st.markdown("<style>[data-testid='stAppViewContainer']{background:linear-gradient(to right,#0f2027,#203a43,#2c5364);color:white;}</style>", unsafe_allow_html=True)

require_login()
model, df = load_data()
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

role_label = ROLE_LABELS.get(st.session_state.role, "")
show_chatbot(total_energy, cost, peak_hour, anomalies, rate, selected_month_name, role_label)

st.markdown("<h1>🔮 Energy Prediction</h1>", unsafe_allow_html=True)

if not can("view_prediction"):
    locked_message("Energy Prediction")
    st.stop()

p1, p2, p3, p4 = st.columns(4)
p_hour    = p1.slider("Hour", 0, 23, 12)
p_day     = p2.slider("Day", 1, 31, 15)
p_month   = p3.slider("Month", 1, 12, selected_month)
p_weekday = p4.selectbox("Weekday", ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"])
wmap      = {"Mon":0,"Tue":1,"Wed":2,"Thu":3,"Fri":4,"Sat":5,"Sun":6}

if st.button("🚀 Predict Energy", use_container_width=False):
    pred     = model.predict(np.array([[p_hour, p_day, p_month, wmap[p_weekday]]]))[0]
    st.success(f"⚡ Predicted Energy: **{pred:.3f} kWh**")
    if can("view_cost"):
        st.info(f"💰 Estimated cost: Rs {pred * rate:.2f}")
        st.info(f"📅 Monthly estimate at this rate: Rs {pred * rate * 24 * 30:.0f}")

    st.subheader("📈 24-Hour Forecast")
    fh    = list(range(24))
    preds = model.predict(np.array([[h, p_day, p_month, wmap[p_weekday]] for h in fh]))
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(fh, preds, color='#3498db', linewidth=2, marker='o', markersize=4)
    ax.fill_between(fh, preds, alpha=0.2, color='#3498db')
    ax.axvline(p_hour, color='#e74c3c', linestyle='--', alpha=0.7, label=f'Selected hour: {p_hour}')
    ax.set_xlabel("Hour of Day"); ax.set_ylabel("kWh"); ax.set_title("Predicted Energy — Next 24 Hours")
    ax.legend(); ax.grid(True, alpha=0.3)
    st.pyplot(fig); plt.close()

st.markdown("---")
st.subheader("📊 Historical Pattern for Comparison")
hourly_avg = filtered_df.groupby('hour')['energy'].mean()
fig2, ax2  = plt.subplots(figsize=(10, 3))
ax2.bar(hourly_avg.index, hourly_avg.values, color='#2ecc71', alpha=0.7)
ax2.set_xlabel("Hour"); ax2.set_ylabel("Avg kWh")
ax2.set_title(f"Historical Hourly Average — {selected_month_name}")
st.pyplot(fig2); plt.close()
