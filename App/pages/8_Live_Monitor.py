import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, ROLE_LABELS
import numpy as np
import time
from datetime import datetime

st.set_page_config(page_title="⚡ Live Monitor", layout="wide")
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

try:
    import plotly.graph_objects as go
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False

def get_live_reading(base_avg, hour=None):
    if hour is None: hour = datetime.now().hour
    hf = 1.3 if hour in range(6,10) else 1.6 if hour in range(18,22) else 0.5 if hour in range(0,5) else 1.0
    return max(0.001, round(base_avg * hf * (1 + np.random.uniform(-0.15,0.15)), 4))

def make_gauge(value, max_val, title):
    clr = "#2ecc71" if value<=max_val*0.5 else "#f39c12" if value<=max_val*0.7 else "#e74c3c"
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta", value=value,
        title={"text":title,"font":{"size":13,"color":"#fff"}},
        number={"font":{"size":20,"color":"#fff"},"suffix":" kWh"},
        delta={"reference":max_val*0.5,"increasing":{"color":"#e74c3c"},"decreasing":{"color":"#2ecc71"}},
        gauge={"axis":{"range":[0,max_val],"tickcolor":"#aaa","tickfont":{"color":"#aaa","size":9}},
               "bar":{"color":clr,"thickness":0.25},"bgcolor":"#1e2a35","bordercolor":"#2e3d4d",
               "steps":[{"range":[0,max_val*0.5],"color":"#0d3320"},{"range":[max_val*0.5,max_val*0.7],"color":"#3d2e00"},{"range":[max_val*0.7,max_val],"color":"#3d0a0a"}],
               "threshold":{"line":{"color":"#ff4444","width":3},"thickness":0.75,"value":max_val*0.7}}
    ))
    fig.update_layout(height=210, margin=dict(l=15,r=15,t=40,b=5), paper_bgcolor="#0f1923", plot_bgcolor="#0f1923", font={"color":"#fff"})
    return fig

if "live_history"       not in st.session_state: st.session_state.live_history=[]
if "live_refresh_count" not in st.session_state: st.session_state.live_refresh_count=0

st.markdown("""<div style='background:#1e2a35;border:1px solid #2e3d4d;border-radius:10px;padding:12px 20px;margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;'>
  <span style='font-size:15px;font-weight:600;color:#fff;'>⚡ Live Energy Monitor</span>
  <div style='display:flex;align-items:center;gap:8px;'><div style='width:8px;height:8px;border-radius:50%;background:#2ecc71;'></div><span style='font-size:12px;color:#2ecc71;font-weight:500;'>LIVE</span></div>
</div>""", unsafe_allow_html=True)

lc1,lc2,lc3,lc4 = st.columns(4)
refresh_interval = lc1.selectbox("🔄 Refresh",    [10,30,60,120], index=1, format_func=lambda x:f"Every {x}s")
alert_threshold  = lc2.number_input("🚨 Alert (kWh/hr)", min_value=0.1, max_value=5.0, value=float(round(avg_energy*1.5,2)), step=0.05)
show_history     = lc3.checkbox("📈 Show History", value=True)
auto_refresh     = lc4.checkbox("🔁 Auto Refresh",  value=True)

now           = datetime.now()
r_main        = get_live_reading(avg_energy,       now.hour)
r_hvac        = get_live_reading(avg_energy*0.4,   now.hour)
r_lights      = get_live_reading(avg_energy*0.15,  now.hour)
r_total       = r_main + r_hvac + r_lights

st.session_state.live_history.append(r_total)
if len(st.session_state.live_history)>60: st.session_state.live_history=st.session_state.live_history[-60:]
st.session_state.live_refresh_count += 1

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("⚡ Total Load",    f"{r_total:.4f} kWh", delta=f"{((r_total-avg_energy)/avg_energy*100):+.1f}% vs avg")
k2.metric("🏭 Main Circuit",  f"{r_main:.4f} kWh")
k3.metric("❄️ HVAC",          f"{r_hvac:.4f} kWh")
k4.metric("💡 Lighting",      f"{r_lights:.4f} kWh")
if can("view_cost"): k5.metric("💰 Cost/Hour", f"Rs {r_total*rate:.2f}", delta=f"Rs {r_total*rate*24:.0f}/day")
else: k5.metric("🕐 Updated", now.strftime("%H:%M:%S"))

st.subheader("📊 Live Gauge Meters")
if not PLOTLY_OK:
    st.warning("Install plotly: `pip install plotly`")
    g1,g2,g3,g4=st.columns(4); g1.metric("Total",f"{r_total:.4f}"); g2.metric("Main",f"{r_main:.4f}"); g3.metric("HVAC",f"{r_hvac:.4f}"); g4.metric("Lights",f"{r_lights:.4f}")
else:
    g1,g2,g3,g4=st.columns(4); mx=avg_energy*3
    with g1: st.plotly_chart(make_gauge(r_total,mx,f"Total<br>{now.strftime('%H:%M:%S')}"), use_container_width=True, config={"displayModeBar":False})
    with g2: st.plotly_chart(make_gauge(r_main, mx*0.7,"Main Circuit"),   use_container_width=True, config={"displayModeBar":False})
    with g3: st.plotly_chart(make_gauge(r_hvac, mx*0.5,"HVAC System"),    use_container_width=True, config={"displayModeBar":False})
    with g4: st.plotly_chart(make_gauge(r_lights,mx*0.3,"Lighting"),      use_container_width=True, config={"displayModeBar":False})

if show_history and len(st.session_state.live_history)>1:
    st.subheader("📈 Live History")
    if PLOTLY_OK:
        import plotly.graph_objects as go
        hist=st.session_state.live_history; n=len(hist)
        fig_h=go.Figure()
        fig_h.add_hline(y=alert_threshold,line_dash="dash",line_color="#e74c3c",annotation_text=f"Alert:{alert_threshold:.3f}",annotation_font_color="#e74c3c")
        fig_h.add_hline(y=avg_energy,line_dash="dot",line_color="#f39c12",annotation_text=f"Avg:{avg_energy:.3f}",annotation_font_color="#f39c12")
        fig_h.add_trace(go.Scatter(x=list(range(n)),y=hist,mode="lines+markers",line=dict(color="#3498db",width=2),marker=dict(size=4,color=["#e74c3c" if v>alert_threshold else "#2ecc71" for v in hist]),fill="tozeroy",fillcolor="rgba(52,152,219,0.15)"))
        fig_h.update_layout(height=240,margin=dict(l=20,r=20,t=20,b=30),paper_bgcolor="#0f1923",plot_bgcolor="#1a2535",font={"color":"#fff"},xaxis=dict(gridcolor="#2e3d4d",color="#aaa"),yaxis=dict(gridcolor="#2e3d4d",color="#aaa",title="kWh"),showlegend=False)
        st.plotly_chart(fig_h,use_container_width=True,config={"displayModeBar":False})

if r_total>alert_threshold: st.error(f"🚨 LIVE ALERT — {r_total:.4f} kWh/hr exceeds threshold ({alert_threshold:.3f})")
elif r_total>avg_energy*1.2: st.warning(f"⚠️ 20% above average — {r_total:.4f} vs {avg_energy:.4f}")
else: st.success(f"✅ Normal — {r_total:.4f} kWh/hr | {now.strftime('%H:%M:%S')} | Refresh #{st.session_state.live_refresh_count}")

st.markdown("---"); st.subheader("📋 Circuit Breakdown")
cdata={"Circuit":["Main","HVAC","Lighting","Total"],"kWh/hr":[f"{r_main:.4f}",f"{r_hvac:.4f}",f"{r_lights:.4f}",f"{r_total:.4f}"],"Share":[f"{r_main/r_total*100:.1f}%",f"{r_hvac/r_total*100:.1f}%",f"{r_lights/r_total*100:.1f}%","100%"],"Status":["🔴 High" if r_main>avg_energy*1.3 else "🟢 Normal","🔴 High" if r_hvac>avg_energy*0.5 else "🟢 Normal","🔴 High" if r_lights>avg_energy*0.2 else "🟢 Normal","🚨 ALERT" if r_total>alert_threshold else "✅ OK"]}
if can("view_cost"): cdata["Cost/Hr"]=[f"Rs {r_main*rate:.2f}",f"Rs {r_hvac*rate:.2f}",f"Rs {r_lights*rate:.2f}",f"Rs {r_total*rate:.2f}"]
st.dataframe(cdata, use_container_width=True)

rc1,rc2=st.columns(2)
if rc1.button("🔄 Refresh Now",  use_container_width=True): st.rerun()
if rc2.button("🗑️ Clear History", use_container_width=True): st.session_state.live_history=[]; st.session_state.live_refresh_count=0; st.rerun()

if auto_refresh:
    st.markdown(f"<div style='background:#0d3320;border:1px solid #1a6640;border-radius:8px;padding:10px 16px;margin-top:12px;'><span style='color:#2ecc71;font-size:13px;'>🔁 Auto-refresh active — next in {refresh_interval}s. Uncheck to stop.</span></div>",unsafe_allow_html=True)
    time.sleep(refresh_interval); st.rerun()
