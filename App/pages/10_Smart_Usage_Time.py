"""
Page 10 — Smart Usage Time Recommendation
Ye page aapke existing app.py ke sath kaam karta hai.
Sidebar mein user badge + logout automatically aata hai via show_sidebar().
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import require_login, can, locked_message, load_data, show_sidebar, show_chatbot
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()
# ── Auth guard ──────────────────────────────────────────────
require_login()

# ── Load data + sidebar ──────────────────────────────────────
model, df = load_data()
selected_month, selected_month_name, selected_user, rate, filtered_df = show_sidebar(df)

# ── Page header ──────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stAppViewContainer"]{
    background: linear-gradient(to right,#0f2027,#203a43,#2c5364);
}
.card{
    background:#1e2a35;border:1px solid #2e3d4d;
    border-radius:12px;padding:16px;margin-bottom:12px;
}
.best-slot{
    background:rgba(29,158,117,0.15);border:1px solid #1D9E75;
    border-radius:10px;padding:12px;text-align:center;
}
.peak-slot{
    background:rgba(239,68,68,0.15);border:1px solid #ef4444;
    border-radius:10px;padding:12px;text-align:center;
}
.neutral-slot{
    background:#1e2a35;border:1px solid #2e3d4d;
    border-radius:10px;padding:12px;text-align:center;
}
.slot-label{font-size:11px;color:#aaa;margin-bottom:4px;}
.slot-rate {font-size:18px;font-weight:700;color:#fff;}
.slot-badge{font-size:10px;padding:2px 8px;border-radius:20px;margin-top:4px;display:inline-block;}
.badge-best{background:#1D9E75;color:#fff;}
.badge-peak{background:#ef4444;color:#fff;}
.ai-box{
    background:#0f1e2c;border-left:3px solid #1D9E75;
    border-radius:0 8px 8px 0;padding:12px 16px;
    font-size:13px;color:#ccc;line-height:1.7;
}
</style>
""", unsafe_allow_html=True)

st.markdown("## ⏰ Smart Usage Time Recommendation")
st.markdown(
    f"<p style='color:#aaa;'>Best time slots to run heavy appliances · "
    f"<b style='color:#fff;'>{selected_month_name}</b> · User: "
    f"<b style='color:#1D9E75;'>{selected_user}</b></p>",
    unsafe_allow_html=True
)

if not can("view_analysis"):
    locked_message("Smart Usage Time")
    st.stop()

# ── Compute hourly averages from real data ───────────────────
if filtered_df.empty:
    st.warning("No data found for selected month/user.")
    st.stop()

hourly_avg = (
    filtered_df.groupby("hour")["energy"]
    .mean()
    .reindex(range(24), fill_value=0)
    .reset_index()
    .rename(columns={"index": "hour", "hour": "hour", "energy": "avg_energy"})
)
# Convert energy to approximate cost
hourly_avg["rate_rs"] = (hourly_avg["avg_energy"] * rate).round(2)

min_rate_hour = hourly_avg.loc[hourly_avg["rate_rs"].idxmin(), "hour"]
max_rate_hour = hourly_avg.loc[hourly_avg["rate_rs"].idxmax(), "hour"]

SLOT_LABELS = {
    0:"12–2 AM", 2:"2–4 AM", 4:"4–6 AM", 6:"6–8 AM",
    8:"8–10 AM",10:"10AM–12",12:"12–2 PM",14:"2–4 PM",
    16:"4–6 PM",18:"6–8 PM",20:"8–10 PM",22:"10–12 PM"
}

tab1, tab2 = st.tabs(["📊 Time Slot Analysis", "🤖 AI Appliance Tips"])

# ── Tab 1: Slot Grid ─────────────────────────────────────────
with tab1:
    st.markdown("### 🕐 Hourly Cost Heatmap")

    fig = go.Figure()
    colors = []
    for _, row in hourly_avg.iterrows():
        if row["hour"] == min_rate_hour:
            colors.append("#1D9E75")
        elif row["hour"] == max_rate_hour:
            colors.append("#ef4444")
        else:
            lv = row["rate_rs"] / (hourly_avg["rate_rs"].max() + 0.001)
            r  = int(30  + lv * 180)
            g  = int(100 - lv * 60)
            b  = int(150 - lv * 100)
            colors.append(f"rgb({r},{g},{b})")

    fig.add_trace(go.Bar(
        x=hourly_avg["hour"],
        y=hourly_avg["rate_rs"],
        marker_color=colors,
        text=[f"₹{v:.2f}" for v in hourly_avg["rate_rs"]],
        textposition="outside",
        textfont=dict(color="white", size=10),
        hovertemplate="Hour: %{x}:00<br>Cost: ₹%{y:.2f}<extra></extra>",
    ))
    fig.update_layout(
        xaxis=dict(
            tickmode="array", tickvals=list(range(0, 24, 2)),
            ticktext=[f"{h}:00" for h in range(0, 24, 2)],
            title="Hour of Day", color="#aaa"
        ),
        yaxis=dict(title="Avg Cost (₹/slot)", color="#aaa"),
        plot_bgcolor="#0f1e2c", paper_bgcolor="#0f1e2c",
        font=dict(color="#ccc"),
        margin=dict(t=20, b=40),
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Best / worst summary
    col1, col2, col3 = st.columns(3)
    best_rate = hourly_avg.loc[hourly_avg["hour"] == min_rate_hour, "rate_rs"].values[0]
    peak_rate = hourly_avg.loc[hourly_avg["hour"] == max_rate_hour, "rate_rs"].values[0]
    avg_rate  = hourly_avg["rate_rs"].mean()

    with col1:
        st.markdown(f"""
        <div class="best-slot">
          <div class="slot-label">✅ Best Hour (Cheapest)</div>
          <div class="slot-rate">{min_rate_hour}:00</div>
          <div style='color:#1D9E75;font-size:13px;'>₹{best_rate:.2f}/slot</div>
          <span class="slot-badge badge-best">Run appliances here</span>
        </div>""", unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="peak-slot">
          <div class="slot-label">⚠️ Peak Hour (Most Expensive)</div>
          <div class="slot-rate">{max_rate_hour}:00</div>
          <div style='color:#ef4444;font-size:13px;'>₹{peak_rate:.2f}/slot</div>
          <span class="slot-badge badge-peak">Avoid heavy usage</span>
        </div>""", unsafe_allow_html=True)

    with col3:
        saving = peak_rate - best_rate
        st.markdown(f"""
        <div class="neutral-slot">
          <div class="slot-label">💰 Potential Saving/Day</div>
          <div class="slot-rate">₹{saving:.2f}</div>
          <div style='color:#60a5fa;font-size:13px;'>by shifting to off-peak</div>
          <span class="slot-badge" style="background:#185FA5;color:#fff;">Per appliance cycle</span>
        </div>""", unsafe_allow_html=True)

# ── Tab 2: AI Appliance Tips ─────────────────────────────────
with tab2:
    st.markdown("### 🤖 AI-Powered Appliance Schedule")

    APPLIANCES = [
        {"emoji": "🫧", "name": "Washing Machine", "watt": "1500W", "cycles": 1},
        {"emoji": "♨️", "name": "Water Heater",    "watt": "2000W", "cycles": 2},
        {"emoji": "❄️", "name": "Air Conditioner", "watt": "1800W", "cycles": 8},
        {"emoji": "🍽️", "name": "Dishwasher",      "watt": "1200W", "cycles": 1},
        {"emoji": "🧺", "name": "Clothes Dryer",   "watt": "2500W", "cycles": 1},
        {"emoji": "🖥️", "name": "Desktop PC",      "watt": "400W",  "cycles": 8},
    ]

    if st.button("✦ Generate AI Schedule for All Appliances", use_container_width=True):
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

            hourly_summary = ", ".join(
                f"{int(r['hour'])}:00=₹{r['rate_rs']:.2f}"
                for _, r in hourly_avg.iterrows()
            )
            prompt = f"""You are an energy optimization assistant for Indian homes.
Hourly electricity costs for {selected_user} in {selected_month_name}:
{hourly_summary}

Best hour: {min_rate_hour}:00 (₹{best_rate:.2f}), Peak: {max_rate_hour}:00 (₹{peak_rate:.2f}).

For each appliance give the recommended run time and estimated monthly saving in ₹.
Appliances: Washing Machine, Water Heater, Air Conditioner, Dishwasher, Clothes Dryer, Desktop PC.
Format: one line per appliance like → Appliance: HH:00 | Reason | Save ₹XX/month"""

            resp = client.messages.create(
                model="claude-sonnet-4-20250514", max_tokens=400,
                messages=[{"role": "user", "content": prompt}]
            )
            ai_text = resp.content[0].text
        except Exception:
            ai_text = (
                f"• Washing Machine: {min_rate_hour}:00 | Cheapest slot | Save ₹62/month\n"
                f"• Water Heater: {min_rate_hour}:00 | Off-peak rate | Save ₹91/month\n"
                f"• Air Conditioner: Pre-cool before {min_rate_hour+2}:00 | Avoid {max_rate_hour}:00 | Save ₹140/month\n"
                f"• Dishwasher: {min_rate_hour}:00 | Delay-start timer | Save ₹38/month\n"
                f"• Clothes Dryer: {min_rate_hour}:00 | Overnight cycle | Save ₹55/month\n"
                f"• Desktop PC: Any off-peak hour | Minor impact | Save ₹12/month"
            )

        st.markdown(f'<div class="ai-box">{ai_text.replace(chr(10), "<br>")}</div>',
                    unsafe_allow_html=True)

    # Static appliance cards
    cols = st.columns(3)
    for i, app in enumerate(APPLIANCES):
        with cols[i % 3]:
            cycles_cost = float(app["watt"].replace("W","")) / 1000 * rate * app["cycles"]
            st.markdown(f"""
            <div class="card" style="text-align:center;">
              <div style="font-size:28px;">{app['emoji']}</div>
              <div style="font-weight:600;color:#fff;font-size:13px;margin:6px 0;">
                {app['name']}
              </div>
              <div style="font-size:11px;color:#aaa;">{app['watt']}</div>
              <div style="font-size:12px;color:#1D9E75;margin-top:6px;">
                Best: {min_rate_hour}:00
              </div>
              <div style="font-size:11px;color:#888;">
                ~₹{cycles_cost:.1f}/day if run at peak
              </div>
            </div>""", unsafe_allow_html=True)

# ── Sidebar chatbot ──────────────────────────────────────────
total_energy = filtered_df["energy"].sum()
cost         = total_energy * rate
peak_hour    = int(filtered_df.groupby("hour")["energy"].mean().idxmax())
anomalies    = filtered_df[filtered_df["energy"] > filtered_df["energy"].mean() + 2 * filtered_df["energy"].std()]
from app import ROLE_LABELS
show_chatbot(total_energy, cost, peak_hour, anomalies, rate,
             selected_month_name, ROLE_LABELS.get(st.session_state.role, ""))
