"""
Page 12 — Solar Panel Recommendation System
Personalized solar plan based on user's actual energy data + Claude AI analysis.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import require_login, can, locked_message, load_data, show_sidebar, show_chatbot, ROLE_LABELS
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()
require_login()

model, df = load_data()
selected_month, selected_month_name, selected_user, rate, filtered_df = show_sidebar(df)

st.markdown("""
<style>
[data-testid="stAppViewContainer"]{
    background:linear-gradient(to right,#0f2027,#203a43,#2c5364);
}
.plan-card{
    background:#1e2a35;border:1px solid #2e3d4d;
    border-radius:12px;padding:18px;
    transition:all 0.2s;cursor:pointer;
}
.plan-card.selected{
    border-color:#1D9E75;
    background:rgba(29,158,117,0.1);
}
.plan-tag{
    display:inline-block;font-size:10px;font-weight:700;
    padding:3px 10px;border-radius:20px;margin-bottom:10px;
    text-transform:uppercase;letter-spacing:0.5px;
}
.tag-green{background:#1D9E75;color:#fff;}
.tag-amber{background:#f59e0b;color:#0f0f0f;}
.tag-blue {background:#185FA5;color:#fff;}
.stat-row{
    display:flex;justify-content:space-between;
    margin-top:10px;border-top:1px solid #2e3d4d;padding-top:10px;
}
.stat-item{text-align:center;}
.stat-val{font-size:16px;font-weight:700;color:#fff;}
.stat-lbl{font-size:10px;color:#aaa;}
.ai-box{
    background:#0f1e2c;border-left:3px solid #1D9E75;
    border-radius:0 8px 8px 0;padding:14px 18px;
    font-size:13px;color:#ccc;line-height:1.8;
}
.feature-check{color:#1D9E75;font-size:12px;margin:3px 0;}
</style>
""", unsafe_allow_html=True)

st.markdown("## ☀️ Solar Panel Recommendation System")
st.markdown(
    f"<p style='color:#aaa;'>Personalized solar plans based on your actual energy data · "
    f"User: <b style='color:#1D9E75;'>{selected_user}</b></p>",
    unsafe_allow_html=True
)

if not can("view_analysis"):
    locked_message("Solar Recommendations")
    st.stop()

# ── Calculate user's actual stats ───────────────────────────
# monthly_kwh  = filtered_df["energy"].sum() if not filtered_df.empty else 280.0
# monthly_bill = monthly_kwh * rate
# annual_kwh   = monthly_kwh * 12
# annual_bill  = monthly_bill * 12

SOLAR_PLANS = [
    {
        "id": 1, "tag": "Most Popular", "tag_class": "tag-green",
        "icon": "☀️", "name": "Vikram Solar 5kW",
        "type": "Grid-Tied", "panels": 12, "panel_watt": "415W",
        "warranty": "25 yr", "price": 280000, "annual_gen_kwh": 7300,
        "features": [
            "Mono PERC high-efficiency panels",
            "Net metering eligible (DGVCL/MGVCL)",
            "MNRE certified installer",
            "Free AMC for 5 years",
        ],
        "subsidy": 78000,
    },
    {
        "id": 2, "tag": "Budget Pick", "tag_class": "tag-amber",
        "icon": "⚡", "name": "Adani Green 3kW",
        "type": "Grid-Tied", "panels": 8, "panel_watt": "375W",
        "warranty": "10 yr", "price": 160000, "annual_gen_kwh": 4380,
        "features": [
            "Polycrystalline panels",
            "PM Surya Ghar subsidy eligible",
            "Quick 2-day installation",
            "Mobile app monitoring",
        ],
        "subsidy": 48000,
    },
    {
        "id": 3, "tag": "Max Savings", "tag_class": "tag-blue",
        "icon": "🔋", "name": "Tata Power 7kW + Battery",
        "type": "Hybrid + Storage", "panels": 18, "panel_watt": "400W",
        "warranty": "25 yr", "price": 520000, "annual_gen_kwh": 10200,
        "features": [
            "10 kWh lithium-ion battery backup",
            "Off-grid capable (power cuts safe)",
            "EV charging port built-in",
            "AI-powered load management",
        ],
        "subsidy": 94000,
    },
]
# ── Home Profile Inputs ──────────────────────────────────────
st.markdown("### 🏠 Your Home Profile")
col1, col2, col3, col4 = st.columns(4)

with col1:
    home_type = st.selectbox(
        "Home Type",
        ["1BHK","2BHK","3BHK","4BHK","Villa"]
    )

with col2:
    roof_area = st.slider(
        "Roof Area (sq ft)",
        100, 3000, 500, step=50
    )

# ── Dynamic Calculation (FIXED LOGIC) ─────────────────────────
# Base usage from dataset
base_kwh = filtered_df["energy"].sum() if not filtered_df.empty else 280.0

# Home type multiplier
home_multiplier = {
    "1BHK": 0.7,
    "2BHK": 1.0,
    "3BHK": 1.3,
    "4BHK": 1.6,
    "Villa": 2.0
}

# Roof factor (bigger house → more usage assumption)
roof_factor = roof_area / 500   # 500 = base reference

# Final calculated usage
monthly_kwh = base_kwh * home_multiplier.get(home_type, 1.0) * roof_factor

# Bill calculation
monthly_bill = monthly_kwh * rate

# Annual values
annual_kwh = monthly_kwh * 12
annual_bill = monthly_bill * 12

# ── Display Updated Metrics ──────────────────────────────────
with col3:
    st.metric("Monthly Usage", f"{monthly_kwh:.1f} kWh")

with col4:
    st.metric("Monthly Bill", f"₹{monthly_bill:.0f}")

# ── Home Profile Inputs ──────────────────────────────────────
# st.markdown("### 🏠 Your Home Profile")
# col1, col2, col3, col4 = st.columns(4)

# with col1:
#     home_type = st.selectbox("Home Type", ["1BHK","2BHK","3BHK","4BHK","Villa"])
# with col2:
#     roof_area = st.slider("Roof Area (sq ft)", 100, 3000, 500, step=50)
# with col3:
#     st.metric("Monthly Usage (from data)", f"{monthly_kwh:.1f} kWh")
# with col4:
#     st.metric("Monthly Bill", f"₹{monthly_bill:.0f}")

# ── Recommendation Logic ─────────────────────────────────────
if monthly_kwh < 150:
    recommended_id = 2
elif monthly_kwh < 400:
    recommended_id = 1
else:
    recommended_id = 3

# ── Plan Cards ───────────────────────────────────────────────
st.markdown("### 📦 Available Solar Plans")
selected_plan_id = st.session_state.get("selected_solar_plan", recommended_id)

cols = st.columns(3)
for i, plan in enumerate(SOLAR_PLANS):
    with cols[i]:
        annual_savings  = min(plan["annual_gen_kwh"], annual_kwh) * rate
        net_cost        = plan["price"] - plan["subsidy"]
        payback         = net_cost / annual_savings if annual_savings > 0 else 99
        roi_10yr        = annual_savings * 10 - net_cost
        is_recommended  = plan["id"] == recommended_id
        is_selected     = plan["id"] == selected_plan_id

        rec_label = "⭐ Recommended for you" if is_recommended else ""
        border_color = "#1D9E75" if is_selected else ("#f59e0b" if is_recommended else "#2e3d4d")

        features_html = "".join(
            f'<div class="feature-check">✓ {f}</div>' for f in plan["features"]
        )

        st.markdown(f"""
        <div style='background:{"rgba(29,158,117,0.08)" if is_selected else "#1e2a35"};
                    border:1px solid {border_color};border-radius:12px;
                    padding:18px;margin-bottom:8px;'>
          {f'<div style="font-size:11px;color:#f59e0b;font-weight:600;margin-bottom:6px;">{rec_label}</div>' if rec_label else ''}
          <span class="plan-tag {plan['tag_class']}">{plan['tag']}</span>
          <div style='font-size:24px;margin-bottom:6px;'>{plan['icon']}</div>
          <div style='font-size:15px;font-weight:700;color:#fff;'>{plan['name']}</div>
          <div style='font-size:11px;color:#aaa;margin-bottom:10px;'>
            {plan['type']} · {plan['panels']} panels · {plan['panel_watt']}
          </div>
          {features_html}
          <div class="stat-row">
            <div class="stat-item">
              <div class="stat-val">₹{plan['price']//1000}k</div>
              <div class="stat-lbl">Total Cost</div>
            </div>
            <div class="stat-item">
              <div class="stat-val">₹{plan['subsidy']//1000}k</div>
              <div class="stat-lbl">Subsidy</div>
            </div>
            <div class="stat-item">
              <div class="stat-val">{payback:.1f} yr</div>
              <div class="stat-lbl">Payback</div>
            </div>
            <div class="stat-item">
              <div class="stat-val">₹{max(0,roi_10yr)//1000:.0f}k</div>
              <div class="stat-lbl">10yr ROI</div>
            </div>
          </div>
          <div style='margin-top:10px;font-size:12px;color:#aaa;'>
            Warranty: {plan['warranty']} · Generates: {plan['annual_gen_kwh']:,} kWh/yr
          </div>
        </div>""", unsafe_allow_html=True)

        if st.button(f"Select This Plan", key=f"sel_{plan['id']}", use_container_width=True):
            st.session_state["selected_solar_plan"] = plan["id"]
            st.rerun()

# ── Savings Chart ─────────────────────────────────────────────
st.markdown("### 📊 10-Year Savings Comparison")
years = list(range(1, 11))
fig   = go.Figure()

for plan in SOLAR_PLANS:
    annual_savings = min(plan["annual_gen_kwh"], max(annual_kwh, 1)) * rate
    # annual_savings = min(plan["annual_gen_kwh"], annual_kwh) * rate
    net_cost       = plan["price"] - plan["subsidy"]
    cumulative     = [annual_savings * y - net_cost for y in years]
    fig.add_trace(go.Scatter(
        x=years, y=cumulative, name=plan["name"],
        mode="lines+markers", line=dict(width=2),
        hovertemplate=f"{plan['name']}<br>Year %{{x}}: ₹%{{y:,.0f}}<extra></extra>",
    ))

fig.add_hline(y=0, line_dash="dash", line_color="white", opacity=0.3)
fig.update_layout(
    plot_bgcolor="#0f1e2c", paper_bgcolor="#0f1e2c",
    font=dict(color="#ccc"),
    xaxis=dict(title="Year", color="#aaa"),
    yaxis=dict(title="Cumulative Net Savings (₹)", color="#aaa"),
    legend=dict(bgcolor="#1e2a35", bordercolor="#2e3d4d"),
    margin=dict(t=20, b=40),
)
st.plotly_chart(fig, use_container_width=True)

# ── AI Personalized Analysis ──────────────────────────────────
st.markdown("### 🤖 AI Personalized Solar Analysis")
chosen = next((p for p in SOLAR_PLANS if p["id"] == selected_plan_id), SOLAR_PLANS[0])

if st.button("✦ Generate AI Analysis for My Home", use_container_width=True):
    annual_sav = min(chosen["annual_gen_kwh"], annual_kwh) * rate
    net        = chosen["price"] - chosen["subsidy"]
    payback    = net / annual_sav if annual_sav > 0 else 99

    prompt = f"""You are a solar energy consultant for Gujarat, India.
Customer profile:
- Home: {home_type}, Roof: {roof_area} sq ft, City: Gujarat
- Monthly usage (from real data): {monthly_kwh:.1f} kWh (₹{monthly_bill:.0f}/month)
- Annual usage: {annual_kwh:.0f} kWh (₹{annual_bill:.0f}/year)
- Selected plan: {chosen['name']} — {chosen['type']}, {chosen['panels']} panels
- Plan cost: ₹{chosen['price']:,}, Subsidy: ₹{chosen['subsidy']:,}, Net: ₹{net:,}
- Estimated payback: {payback:.1f} years
- Annual generation: {chosen['annual_gen_kwh']:,} kWh

Provide a personalized analysis in 5 points:
1. Is this the right plan for this user? (consider usage vs generation)
2. Exact annual & monthly savings in ₹
3. PM Surya Ghar subsidy details and how to claim
4. Roof area check — will {chosen['panels']} panels fit in {roof_area} sq ft?
5. One installation/maintenance tip specific to Gujarat climate

Be specific with ₹ numbers. Keep each point to 2 sentences."""

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
        resp = client.messages.create(
            model="claude-sonnet-4-20250514", max_tokens=600,
            messages=[{"role": "user", "content": prompt}]
        )
        ai_text = resp.content[0].text
    except Exception:
        ai_text = (
            f"1. **Plan fit:** {chosen['name']} is {'well-suited' if chosen['id']==recommended_id else 'a viable option'} "
            f"for your {monthly_kwh:.0f} kWh/month usage — it generates {chosen['annual_gen_kwh']:,} kWh/yr, "
            f"covering {'most' if chosen['annual_gen_kwh']/12 >= monthly_kwh else 'part'} of your consumption.\n\n"
            f"2. **Savings:** Annual saving ≈ ₹{min(chosen['annual_gen_kwh'],annual_kwh)*rate:,.0f} "
            f"(₹{min(chosen['annual_gen_kwh'],annual_kwh)*rate/12:,.0f}/month after grid net metering.\n\n"
            f"3. **PM Surya Ghar Subsidy:** You qualify for ₹{chosen['subsidy']:,} subsidy under this scheme. "
            f"Apply at pmsuryagarh.gov.in with Aadhar + electricity bill. Processing takes 30–45 days.\n\n"
            f"4. **Roof check:** {chosen['panels']} panels × ~20 sq ft each = ~{chosen['panels']*20} sq ft needed. "
            f"Your {roof_area} sq ft roof {'can fit them' if roof_area >= chosen['panels']*20 else 'may need creative layout — consult installer'}.\n\n"
            f"5. **Gujarat tip:** Install panels at 20–22° tilt facing south. Clean panels weekly during "
            f"summer (May–June) as dust significantly reduces output in Gujarat's dry climate."
        )

    st.markdown(
        f'<div class="ai-box">{ai_text.replace(chr(10),"<br>")}</div>',
        unsafe_allow_html=True
    )

# ── PM Surya Ghar Info ───────────────────────────────────────
with st.expander("ℹ️ PM Surya Ghar Muft Bijli Yojana — Subsidy Details"):
    st.markdown("""
    | System Size | Central Subsidy |
    |-------------|----------------|
    | Up to 2 kW  | ₹30,000/kW     |
    | 2–3 kW      | ₹18,000/kW     |
    | Above 3 kW  | ₹9,000/kW (max ₹78,000) |
    
    **How to Apply:**
    1. Visit [pmsuryagarh.gov.in](https://pmsuryagarh.gov.in)
    2. Register with Aadhaar + electricity consumer number
    3. Choose empanelled installer from DISCOM list
    4. Subsidy credited directly to bank account post-installation
    """)

# Chatbot
total_energy = filtered_df["energy"].sum() if not filtered_df.empty else 0
cost         = total_energy * rate
peak_hour    = int(filtered_df.groupby("hour")["energy"].mean().idxmax()) if not filtered_df.empty else 18
anomalies    = filtered_df[filtered_df["energy"] > filtered_df["energy"].mean() + 2 * filtered_df["energy"].std()] if not filtered_df.empty else pd.DataFrame()
show_chatbot(total_energy, cost, peak_hour, anomalies, rate,
             selected_month_name, ROLE_LABELS.get(st.session_state.role, ""))
