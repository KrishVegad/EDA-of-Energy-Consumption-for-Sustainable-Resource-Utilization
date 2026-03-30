import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, show_chatbot, ROLE_LABELS
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="🏆 Leaderboard", layout="wide")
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

role_label = ROLE_LABELS.get(st.session_state.role, "")
show_chatbot(total_energy, cost, peak_hour, anomalies, rate, selected_month_name, role_label)

st.markdown("<h1>🏆 Efficiency Leaderboard</h1>", unsafe_allow_html=True)
if not can("view_analysis"): locked_message("Leaderboard"); st.stop()

@st.cache_data
def build_leaderboard(dataframe, month_num, rate_per_kwh):
    board=[]
    for uid in dataframe['LCLid'].unique():
        udf=dataframe[(dataframe['LCLid']==uid)&(dataframe['month']==month_num)]
        if len(udf)<10: continue
        ua=udf['energy'].mean(); ut=udf['energy'].sum()
        uz=(udf['energy']-udf['energy'].mean())/udf['energy'].std()
        board.append({"user":uid,"total_kwh":round(ut,2),"avg_kwh":round(ua,4),"max_kwh":round(udf['energy'].max(),3),"cost":round(ut*rate_per_kwh,2),"co2":round(ut*0.92,2),"score":round(max(0,100-ua*50),1),"peak_hour":int(udf.groupby('hour')['energy'].mean().idxmax()),"anomalies":int((uz>2).sum())})
    if not board: return pd.DataFrame()
    bdf=pd.DataFrame(board).sort_values("score",ascending=False).reset_index(drop=True)
    bdf['rank']=bdf.index+1
    bdf['medal']=bdf['rank'].apply(lambda r:"🥇" if r==1 else "🥈" if r==2 else "🥉" if r==3 else "🟢" if r<=len(bdf)*0.25 else "🔴" if r>=len(bdf)-2 else "🔵")
    bdf['grade']=bdf['score'].apply(lambda s:"A+" if s>=85 else "A" if s>=75 else "B+" if s>=65 else "B" if s>=55 else "C" if s>=45 else "D")
    oa=bdf['avg_kwh'].mean()
    bdf['vs_avg_pct']=((bdf['avg_kwh']-oa)/oa*100).round(1)
    return bdf

board_df = build_leaderboard(df, selected_month, rate)
if board_df.empty:
    st.warning("Not enough data for leaderboard this month."); st.stop()

total_users   = len(board_df)
current_rank  = int(board_df[board_df['user']==selected_user]['rank'].values[0])   if selected_user in board_df['user'].values else None
current_score = float(board_df[board_df['user']==selected_user]['score'].values[0]) if current_rank else 0
current_grade = board_df[board_df['user']==selected_user]['grade'].values[0]        if current_rank else "N/A"

k1,k2,k3,k4,k5=st.columns(5)
k1.metric("👥 Users",     total_users)
k2.metric("🏆 #1 Score",  f"{board_df.iloc[0]['score']:.1f}", delta=board_df.iloc[0]['user'])
k3.metric("📊 Avg Score", f"{board_df['score'].mean():.1f}")
if current_rank:
    k4.metric("📍 Your Rank",       f"#{current_rank}/{total_users}", delta=f"Grade:{current_grade}")
    k5.metric("📈 Your Percentile", f"Top {100-round((1-current_rank/total_users)*100)}%")

st.markdown("---"); st.markdown("### 🏆 Top 3 Podium")
top3=board_df.head(3); pod1,pod2,pod3=st.columns(3)
for col,idx,medal,color,place in [(pod2,0,"🥇","#FFD700","1st"),(pod1,1,"🥈","#C0C0C0","2nd"),(pod3,2,"🥉","#CD7F32","3rd")]:
    if idx>=len(top3): continue
    row=top3.iloc[idx]; is_you=row['user']==selected_user
    with col:
        st.markdown(f"""<div style='background:#1e2a35;border:{"2px" if is_you else "1px"} solid {color};border-radius:12px;padding:18px 14px;text-align:center;'>
          <div style='font-size:42px;'>{medal}</div>
          <div style='font-size:11px;color:{color};font-weight:600;margin-bottom:4px;'>{place} Place</div>
          <div style='font-size:13px;font-weight:600;color:#fff;'>{row['user']}</div>
          <div style='font-size:28px;font-weight:700;color:{color};margin:8px 0;'>{row['score']:.0f}</div>
          <div style='font-size:10px;color:#aaa;'>Efficiency Score</div>
          <div style='background:{color}22;border-radius:20px;padding:3px 10px;margin-top:8px;font-size:12px;font-weight:700;color:{color};'>Grade {row['grade']}</div>
          <div style='margin-top:8px;font-size:11px;color:#aaa;'>{row['avg_kwh']:.4f} kWh avg · {row['anomalies']} alerts</div>
          {'<div style="font-size:10px;color:#3498db;margin-top:4px;">👤 YOU</div>' if is_you else ''}
        </div>""",unsafe_allow_html=True)

if current_rank and current_rank>3:
    ur=board_df[board_df['user']==selected_user].iloc[0]
    pc="#e74c3c" if current_rank>total_users*0.75 else "#f39c12" if current_rank>total_users*0.5 else "#2ecc71"
    st.markdown("---")
    st.markdown(f"""<div style='background:#1e2a35;border:2px solid #3498db;border-radius:10px;padding:14px 18px;'>
      <div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;'>
        <div><div style='font-size:11px;color:#aaa;'>📍 YOUR POSITION</div><div style='font-size:14px;font-weight:600;color:#fff;'>{ur['user']}</div></div>
        <div style='text-align:center;'><div style='font-size:26px;font-weight:700;color:{pc};'>#{current_rank}</div><div style='font-size:10px;color:#aaa;'>of {total_users}</div></div>
        <div style='text-align:center;'><div style='font-size:22px;font-weight:700;color:#fff;'>{ur['score']:.1f}</div><div style='font-size:10px;color:#aaa;'>Score</div></div>
        <div style='text-align:center;'><div style='font-size:18px;font-weight:700;color:{"#e74c3c" if ur["grade"] in ["C","D"] else "#2ecc71"};'>{ur['grade']}</div><div style='font-size:10px;color:#aaa;'>Grade</div></div>
        <div style='font-size:11px;color:#aaa;'>Avg: {ur['avg_kwh']:.4f} kWh<br>{'🔴 Above avg' if ur['vs_avg_pct']>0 else '🟢 Below avg'} {ur['vs_avg_pct']:+.1f}%</div>
      </div></div>""",unsafe_allow_html=True)

st.markdown("---"); st.markdown("### 📋 Full Rankings")
lbc1,lbc2=st.columns(2)
show_top=lbc1.selectbox("Show top",[10,25,50,"All"],index=0)
sort_by=lbc2.selectbox("Sort by",["Score","Total kWh","Avg kWh","Anomalies"],index=0)
sm={"Score":("score",False),"Total kWh":("total_kwh",True),"Avg kWh":("avg_kwh",True),"Anomalies":("anomalies",True)}
sc,sa=sm[sort_by]; ddf=board_df.sort_values(sc,ascending=sa)
if show_top!="All": ddf=ddf.head(int(show_top))
trows=[{"":("(you) "+r['medal'] if r['user']==selected_user else r['medal']),"Rank":f"#{int(r['rank'])}","User":r['user'],"Score":f"{r['score']:.1f}","Grade":r['grade'],"Avg kWh":f"{r['avg_kwh']:.4f}","vs Avg":f"{r['vs_avg_pct']:+.1f}%","Alerts":str(r['anomalies']),"Peak":f"{r['peak_hour']}:00"} for _,r in ddf.iterrows()]
st.dataframe(pd.DataFrame(trows),use_container_width=True,hide_index=True)

st.markdown("---"); st.markdown("### 📊 Score Distribution")
ch1,ch2=st.columns(2)
with ch1:
    t20=board_df.head(min(20,len(board_df)))
    clrs=['#FFD700' if r==1 else '#C0C0C0' if r==2 else '#CD7F32' if r==3 else '#3498db' if u==selected_user else '#2ecc71' if s>=70 else '#f39c12' if s>=50 else '#e74c3c' for r,u,s in zip(t20['rank'],t20['user'],t20['score'])]
    fig,ax=plt.subplots(figsize=(8,6))
    bars=ax.barh([f"{'→ ' if u==selected_user else ''}{u[-6:]}" for u in t20['user']],t20['score'].tolist(),color=clrs,alpha=0.88,height=0.65)
    ax.axvline(70,color='white',linestyle='--',alpha=0.4)
    for bar,val in zip(bars,t20['score']): ax.text(val+0.3,bar.get_y()+bar.get_height()/2,f'{val:.1f}',va='center',fontsize=8,color='white')
    ax.set_xlabel("Score"); ax.set_title("Top 20 Scores",color='white')
    ax.set_facecolor('#1a2535'); ax.figure.set_facecolor('#0f1923'); ax.tick_params(colors='white',labelsize=8); ax.xaxis.label.set_color('white')
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
    for sp in ['bottom','left']: ax.spines[sp].set_color('#2e3d4d')
    plt.tight_layout(); st.pyplot(fig); plt.close()
with ch2:
    gc=board_df['grade'].value_counts()
    gcols={'A+':'#FFD700','A':'#2ecc71','B+':'#27ae60','B':'#3498db','C':'#f39c12','D':'#e74c3c'}
    fig2,ax2=plt.subplots(figsize=(6,6))
    wedges,texts,autotexts=ax2.pie(gc.values,labels=[f"Grade {g}" for g in gc.index],autopct='%1.1f%%',colors=[gcols.get(g,'#aaa') for g in gc.index],startangle=90,wedgeprops=dict(edgecolor='#0f1923',linewidth=2))
    for t in texts: t.set_color('white'); t.set_fontsize(10)
    for t in autotexts: t.set_color('white'); t.set_fontsize(9)
    ax2.set_title("Grade Distribution",color='white'); ax2.figure.set_facecolor('#0f1923')
    plt.tight_layout(); st.pyplot(fig2); plt.close()

st.markdown("---"); st.markdown("### ⚠️ Bottom 3 — Needs Improvement")
bot3=board_df.tail(3).iloc[::-1]; b1,b2,b3=st.columns(3)
for col,(_,row) in zip([b1,b2,b3],bot3.iterrows()):
    with col:
        st.markdown(f"""<div style='background:#1e2a35;border:1px solid #e74c3c44;border-radius:10px;padding:14px;text-align:center;'>
          <div style='font-size:26px;'>⚠️</div>
          <div style='font-size:12px;font-weight:600;color:#fff;margin:6px 0;'>{'👤 ' if row['user']==selected_user else ''}{row['user']}</div>
          <div style='font-size:20px;font-weight:700;color:#e74c3c;'>{row['score']:.1f}</div>
          <div style='font-size:10px;color:#aaa;'>Score — Grade {row['grade']}</div>
          <div style='font-size:11px;color:#aaa;margin-top:8px;'>Avg: {row['avg_kwh']:.4f} kWh<br>Anomalies: {row['anomalies']}<br>Rank #{int(row['rank'])} of {total_users}</div>
          <div style='background:#e74c3c22;border-radius:6px;padding:5px;margin-top:8px;font-size:10px;color:#e74c3c;'>💡 Reduce peak hour usage</div>
        </div>""",unsafe_allow_html=True)

if current_rank:
    st.markdown("---"); st.markdown(f"### 💡 Your Improvement Plan — {selected_user}")
    gap_top=board_df.iloc[0]['score']-current_score
    t1,t2,t3=st.columns(3)
    t1.info(f"📈 **To reach #1:** Improve by **{gap_top:.1f} points**")
    if current_rank>1:
        above=board_df[board_df['rank']==current_rank-1]['score'].values[0]
        t2.success(f"⬆️ **Next rank:** Improve by **{above-current_score:.1f} points**")
    t3.warning(f"🎯 **Quick win:** Avoid peak **{peak_hour}:00** & fix {len(anomalies)} anomalies")

if can("download_report"):
    st.markdown("---")
    dl=board_df[['rank','medal','user','score','grade','avg_kwh','total_kwh','anomalies','peak_hour']].copy()
    if can("view_cost"): dl['cost_rs']=board_df['cost']
    st.download_button("📥 Download Leaderboard", dl.to_csv(index=False), f"leaderboard_{selected_month_name}.csv")
