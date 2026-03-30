import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, ROLE_LABELS
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="🗺️ Multi-Site Map", layout="wide")
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()
st.markdown("<style>[data-testid='stAppViewContainer']{background:linear-gradient(to right,#0f2027,#203a43,#2c5364);color:white;}</style>", unsafe_allow_html=True)

require_login()
_, df = load_data()
selected_month, selected_month_name, selected_user, rate, filtered_df = show_sidebar(df)

try:
    import folium
    from streamlit_folium import st_folium
    FOLIUM_OK = True
except ImportError:
    FOLIUM_OK = False

SITES_DATA = {
    "Surat Plant":   {"lat":21.1702,"lon":72.8311,"city":"Surat",    "state":"Gujarat",    "capacity_kw":500,"dept":"Manufacturing"},
    "Ahmedabad Unit":{"lat":23.0225,"lon":72.5714,"city":"Ahmedabad","state":"Gujarat",    "capacity_kw":800,"dept":"Assembly"},
    "Mumbai Office": {"lat":19.0760,"lon":72.8777,"city":"Mumbai",   "state":"Maharashtra","capacity_kw":300,"dept":"HQ Office"},
    "Delhi Branch":  {"lat":28.6139,"lon":77.2090,"city":"Delhi",    "state":"Delhi",      "capacity_kw":400,"dept":"Sales"},
    "Pune Factory":  {"lat":18.5204,"lon":73.8567,"city":"Pune",     "state":"Maharashtra","capacity_kw":600,"dept":"Manufacturing"},
    "Chennai Unit":  {"lat":13.0827,"lon":80.2707,"city":"Chennai",  "state":"Tamil Nadu", "capacity_kw":450,"dept":"Production"},
    "Bangalore Tech":{"lat":12.9716,"lon":77.5946,"city":"Bangalore","state":"Karnataka",  "capacity_kw":350,"dept":"R&D"},
    "Hyderabad Hub": {"lat":17.3850,"lon":78.4867,"city":"Hyderabad","state":"Telangana",  "capacity_kw":420,"dept":"Warehouse"},
    "Kolkata Depot": {"lat":22.5726,"lon":88.3639,"city":"Kolkata",  "state":"West Bengal","capacity_kw":280,"dept":"Distribution"},
    "Jaipur Store":  {"lat":26.9124,"lon":75.7873,"city":"Jaipur",   "state":"Rajasthan",  "capacity_kw":200,"dept":"Retail"},
    "Vadodara Plant":{"lat":22.3072,"lon":73.1812,"city":"Vadodara", "state":"Gujarat",    "capacity_kw":380,"dept":"Manufacturing"},
    "Rajkot Unit":   {"lat":22.3039,"lon":70.8022,"city":"Rajkot",   "state":"Gujarat",    "capacity_kw":250,"dept":"Assembly"},
}

@st.cache_data
def generate_site_metrics(month, rate_per_kwh):
    np.random.seed(month*42); result={}
    for sn,info in SITES_DATA.items():
        cap=info["capacity_kw"]; lp=np.random.uniform(0.55,0.95)
        tkwh=cap*lp*30*24*np.random.uniform(0.008,0.015)
        cs=tkwh*rate_per_kwh; bud=cap*0.012*30*24*rate_per_kwh
        st,cl,ic=("Critical","#e74c3c","🔴") if lp>0.85 else ("Warning","#f39c12","🟡") if lp>0.72 else ("Normal","#2ecc71","🟢")
        result[sn]={**info,"total_kwh":round(tkwh,1),"avg_kwh":round(tkwh/(30*24),3),"cost":round(cs,0),"co2":round(tkwh*0.92,1),"score":round(max(0,100-lp*60),1),"anomalies":int(np.random.poisson(2)),"load_pct":round(lp*100,1),"budget":round(bud,0),"budget_pct":round((cs/bud)*100,1),"status":st,"color":cl,"icon":ic}
    return result

st.markdown("<h1>🗺️ Multi-Site Energy Dashboard</h1>", unsafe_allow_html=True)
if not can("view_analysis"): locked_message("Multi-Site Map"); st.stop()

site_data = generate_site_metrics(selected_month, rate)
critical  = sum(1 for s in site_data.values() if s['status']=='Critical')
warning   = sum(1 for s in site_data.values() if s['status']=='Warning')
normal    = sum(1 for s in site_data.values() if s['status']=='Normal')
tot_kwh   = sum(s['total_kwh'] for s in site_data.values())
tot_cost  = sum(s['cost']      for s in site_data.values())

k1,k2,k3,k4,k5,k6 = st.columns(6)
k1.metric("🏭 Sites",    len(site_data)); k2.metric("🔴 Critical",critical)
k3.metric("🟡 Warning",  warning);        k4.metric("🟢 Normal",  normal)
if can("view_cost"): k5.metric("💰 Total Cost",f"Rs {tot_cost/100000:.1f}L")
k6.metric("⚡ Total kWh", f"{tot_kwh/1000:.1f}K")
st.markdown("---")

map_col, list_col = st.columns([3,2])
with map_col:
    st.subheader("🗺️ India Site Map")
    if not FOLIUM_OK:
        st.warning("Install: `pip install folium streamlit-folium`")
        st.dataframe(pd.DataFrame([{"Site":s,"City":info['city'],"Status":f"{info['icon']} {info['status']}","kWh":info['total_kwh'],"Score":info['score']} for s,info in site_data.items()]),use_container_width=True)
    else:
        m=folium.Map(location=[20.5937,78.9629],zoom_start=5,tiles="CartoDB positron")
        cmap={"Critical":"red","Warning":"orange","Normal":"green"}
        for sn,info in site_data.items():
            popup=f'<div style="font-family:Arial;min-width:180px;"><b>{sn}</b><br><small>{info["city"]}, {info["state"]}</small><hr style="margin:4px 0;"><table style="font-size:11px;"><tr><td>Status</td><td><b style="color:{info["color"]};">{info["icon"]} {info["status"]}</b></td></tr><tr><td>kWh</td><td><b>{info["total_kwh"]:,.0f}</b></td></tr><tr><td>Score</td><td><b>{info["score"]}/100</b></td></tr><tr><td>Load</td><td><b>{info["load_pct"]}%</b></td></tr></table></div>'
            folium.CircleMarker(location=[info['lat'],info['lon']],radius=12,color=cmap[info['status']],fill=True,fill_color=cmap[info['status']],fill_opacity=0.8,popup=folium.Popup(popup,max_width=220),tooltip=f"{sn} — {info['icon']} {info['status']} | {info['total_kwh']:,.0f} kWh").add_to(m)
            folium.Marker(location=[info['lat']+0.4,info['lon']],icon=folium.DivIcon(html=f'<div style="font-size:9px;font-weight:bold;color:#2c3e50;white-space:nowrap;text-shadow:1px 1px 2px #fff;">{info["city"]}</div>',icon_size=(80,20),icon_anchor=(40,0))).add_to(m)
        st_folium(m, width=550, height=500)

with list_col:
    st.subheader("📋 Site Status")
    filt=st.selectbox("Filter",["All Sites","🔴 Critical","🟡 Warning","🟢 Normal"],key="sf")
    for sn,info in sorted(site_data.items(),key=lambda x:(0 if x[1]['status']=='Critical' else 1 if x[1]['status']=='Warning' else 2)):
        if filt!="All Sites":
            if "Critical" in filt and info['status']!='Critical': continue
            if "Warning"  in filt and info['status']!='Warning':  continue
            if "Normal"   in filt and info['status']!='Normal':   continue
        st.markdown(f"""<div style='border-left:4px solid {info["color"]};background:#1e2a35;border-radius:6px;padding:10px 14px;margin-bottom:8px;'>
          <div style='display:flex;justify-content:space-between;'><span style='font-weight:600;font-size:13px;color:#fff;'>{info["icon"]} {sn}</span><span style='font-size:11px;color:{info["color"]};'>{info["status"]}</span></div>
          <div style='font-size:11px;color:#aaa;margin-top:4px;'>{info["city"]} · {info["dept"]} · {info["load_pct"]}%</div>
          <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin-top:8px;font-size:11px;'>
            <div style='text-align:center;'><div style='color:#aaa;'>kWh</div><div style='color:#fff;font-weight:600;'>{info["total_kwh"]:,.0f}</div></div>
            <div style='text-align:center;'><div style='color:#aaa;'>Score</div><div style='color:#fff;font-weight:600;'>{info["score"]}</div></div>
            <div style='text-align:center;'><div style='color:#aaa;'>Alerts</div><div style='color:{"#e74c3c" if info["anomalies"]>0 else "#2ecc71"};font-weight:600;'>{info["anomalies"]}</div></div>
          </div></div>""",unsafe_allow_html=True)

st.markdown("---"); st.subheader("📊 Site Comparison")
ct1,ct2,ct3 = st.tabs(["⚡ Energy","💰 Budget","🏆 Ranking"])
with ct1:
    ss=sorted(site_data.items(),key=lambda x:x[1]['total_kwh'],reverse=True)
    fig,ax=plt.subplots(figsize=(10,6))
    bars=ax.barh([s[0].replace(" ","\n") for s in ss],[s[1]['total_kwh'] for s in ss],color=[s[1]['color'] for s in ss],alpha=0.85,height=0.6)
    ax.axvline(np.mean([s[1]['total_kwh'] for s in ss]),color='white',linestyle='--',alpha=0.5)
    for bar,val in zip(bars,[s[1]['total_kwh'] for s in ss]): ax.text(val+max([s[1]['total_kwh'] for s in ss])*0.01,bar.get_y()+bar.get_height()/2,f'{val:,.0f}',va='center',fontsize=8,color='white')
    ax.set_facecolor('#1a2535'); ax.figure.set_facecolor('#0f1923'); ax.tick_params(colors='white'); ax.xaxis.label.set_color('white'); ax.title.set_color('white')
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
    for sp in ['bottom','left']: ax.spines[sp].set_color('#2e3d4d')
    ax.set_title(f"Energy by Site — {selected_month_name}",color='white')
    plt.tight_layout(); st.pyplot(fig); plt.close()
with ct2:
    if can("view_cost"):
        sl=list(site_data.keys()); ac=[site_data[s]['cost'] for s in sl]; bc=[site_data[s]['budget'] for s in sl]
        x=np.arange(len(sl)); fig2,ax2=plt.subplots(figsize=(12,5))
        bars_a=ax2.bar(x-0.175,ac,0.35,label='Actual',color='#3498db',alpha=0.85); ax2.bar(x+0.175,bc,0.35,label='Budget',color='#2ecc71',alpha=0.85)
        for i,(a,b) in enumerate(zip(ac,bc)):
            if a>b: bars_a[i].set_color('#e74c3c')
        ax2.set_xticks(x); ax2.set_xticklabels([s.replace(" ","\n") for s in sl],fontsize=8)
        ax2.set_facecolor('#1a2535'); ax2.figure.set_facecolor('#0f1923'); ax2.tick_params(colors='white'); ax2.title.set_color('white')
        for sp in ['top','right']: ax2.spines[sp].set_visible(False)
        for sp in ['bottom','left']: ax2.spines[sp].set_color('#2e3d4d')
        ax2.legend(facecolor='#1a2535',labelcolor='white'); ax2.set_title(f"Actual vs Budget — {selected_month_name}",color='white')
        plt.tight_layout(); st.pyplot(fig2); plt.close()
        over=[(s,site_data[s]['cost']-site_data[s]['budget']) for s in sl if site_data[s]['cost']>site_data[s]['budget']]
        if over: st.error("🚨 Over budget: "+", ".join([f"{s} (+Rs {v:,.0f})" for s,v in over]))
        else: st.success("✅ All sites within budget!")
    else: st.info("🔒 Cost data restricted.")
with ct3:
    rs=sorted(site_data.items(),key=lambda x:x[1]['score'],reverse=True)
    fig3,ax3=plt.subplots(figsize=(10,6))
    rc=['#FFD700','#C0C0C0','#CD7F32']+['#e74c3c' if v<40 else '#3498db' for v in [r[1]['score'] for r in rs[3:]]]
    bars3=ax3.barh([r[0].replace(" ","\n") for r in rs],[r[1]['score'] for r in rs],color=rc,alpha=0.9,height=0.6)
    ax3.axvline(70,color='white',linestyle='--',alpha=0.4)
    for bar,val in zip(bars3,[r[1]['score'] for r in rs]): ax3.text(val+0.5,bar.get_y()+bar.get_height()/2,f'{val:.1f}',va='center',fontsize=9,color='white')
    ax3.set_facecolor('#1a2535'); ax3.figure.set_facecolor('#0f1923'); ax3.tick_params(colors='white'); ax3.title.set_color('white')
    for sp in ['top','right']: ax3.spines[sp].set_visible(False)
    for sp in ['bottom','left']: ax3.spines[sp].set_color('#2e3d4d')
    ax3.set_title("Site Efficiency Leaderboard",color='white'); plt.tight_layout(); st.pyplot(fig3); plt.close()
    st.warning("⚠️ Bottom 3: "+", ".join([f"**{s[0]}** ({s[1]['score']:.0f}/100)" for s in rs[-3:]]))

st.markdown("---"); st.subheader("📋 All Sites")
tbl=[]
for sn,info in site_data.items():
    row={"Site":sn,"City":info['city'],"Status":f"{info['icon']} {info['status']}","Load %":f"{info['load_pct']}%","kWh":f"{info['total_kwh']:,.0f}","Score":f"{info['score']}/100","Anomalies":info['anomalies'],"CO2":f"{info['co2']:,.0f} kg"}
    if can("view_cost"): row["Cost"]=f"Rs {info['cost']:,.0f}"; row["Budget %"]=f"{info['budget_pct']}%"
    tbl.append(row)
st.dataframe(pd.DataFrame(tbl),use_container_width=True,hide_index=True)
if can("download_report"): st.download_button("📥 Download",pd.DataFrame(tbl).to_csv(index=False),f"multisite_{selected_month_name}.csv")
