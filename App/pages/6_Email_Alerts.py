import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, show_chatbot, ROLE_LABELS
import smtplib, ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from email.mime.base      import MIMEBase
from email                import encoders
from datetime             import datetime

st.set_page_config(page_title="📧 Email Alerts", layout="wide")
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

st.markdown("<h1>📧 Email Alert System</h1>", unsafe_allow_html=True)

if not can("view_analysis"):
    locked_message("Email Alerts"); st.stop()

def build_html_email(user_email, sel_user, sel_month, tot_e, avg_e, max_e,
                     cost_v, co2_v, pk_h, sc_v, thresh, anom_c, rate_v, alert_type="threshold"):
    ac = "#e74c3c" if alert_type=="threshold" else "#f39c12"
    at = "🚨 Energy Threshold Exceeded!" if alert_type=="threshold" else "⚠️ Anomaly Detected!"
    am = (f"Total energy of <b>{tot_e:.2f} kWh</b> exceeded threshold of <b>{thresh:.2f} kWh</b>."
          if alert_type=="threshold" else f"<b>{anom_c} anomalies</b> detected for {sel_month}.")
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
body{{font-family:Arial,sans-serif;background:#f4f4f4;margin:0;padding:0}}
.wrap{{max-width:600px;margin:30px auto;background:#fff;border-radius:10px;overflow:hidden}}
.hdr{{background:linear-gradient(135deg,#0f2027,#2c5364);padding:28px;text-align:center}}
.hdr h1{{color:#fff;margin:0;font-size:20px}}.hdr p{{color:#aaa;margin:6px 0 0;font-size:12px}}
.alert{{background:{ac};color:#fff;padding:14px 24px;text-align:center;font-size:15px;font-weight:bold}}
.body{{padding:24px}}
.grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:18px 0}}
.kpi{{background:#f8f9fa;border-radius:8px;padding:12px;text-align:center;border-left:4px solid {ac}}}
.kv{{font-size:20px;font-weight:bold;color:#2c3e50;margin:4px 0}}
.kl{{font-size:10px;color:#7f8c8d;text-transform:uppercase}}
.sec{{background:#f8f9fa;border-radius:8px;padding:14px;margin:14px 0}}
.sec h3{{margin:0 0 8px;color:#2c3e50;font-size:13px}}
.row{{display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px solid #ecf0f1;font-size:12px}}
.row:last-child{{border-bottom:none}}.lbl{{color:#7f8c8d}}.val{{font-weight:bold;color:#2c3e50}}
.tips{{background:#eafaf1;border-radius:8px;padding:14px;margin:14px 0}}
.tips h3{{color:#27ae60;margin:0 0 8px;font-size:13px}}.tips li{{font-size:12px;color:#2c3e50;margin:5px 0}}
.ftr{{background:#2c3e50;color:#aaa;text-align:center;padding:14px;font-size:11px}}
</style></head><body><div class="wrap">
<div class="hdr"><h1>⚡ Smart Energy AI Dashboard</h1><p>Alert — {datetime.now().strftime('%d %b %Y, %I:%M %p')}</p></div>
<div class="alert">{at}</div>
<div class="body"><p style="font-size:13px;color:#2c3e50;">Dear <b>{user_email}</b>,<br><br>{am}<br>Report for <b>{sel_user}</b> — <b>{sel_month}</b>.</p>
<div class="grid">
<div class="kpi"><div class="kl">Total Energy</div><div class="kv">{tot_e:.1f}</div><div class="kl">kWh</div></div>
<div class="kpi"><div class="kl">Cost</div><div class="kv">Rs {cost_v:.0f}</div><div class="kl">This Month</div></div>
<div class="kpi"><div class="kl">Score</div><div class="kv">{sc_v:.0f}</div><div class="kl">Out of 100</div></div>
</div>
<div class="sec"><h3>📊 Statistics</h3>
<div class="row"><span class="lbl">Avg kWh/hr</span><span class="val">{avg_e:.3f}</span></div>
<div class="row"><span class="lbl">Max Usage</span><span class="val">{max_e:.3f} kWh</span></div>
<div class="row"><span class="lbl">Peak Hour</span><span class="val">{pk_h}:00 hrs</span></div>
<div class="row"><span class="lbl">CO2</span><span class="val">{co2_v:.2f} kg</span></div>
<div class="row"><span class="lbl">Anomalies</span><span class="val" style="color:{'#e74c3c' if anom_c>0 else '#27ae60'}">{anom_c} {'⚠️' if anom_c>0 else '✅'}</span></div>
</div>
<div class="tips"><h3>💡 Recommendations</h3><ul>
<li>Shift loads away from <b>{pk_h}:00</b> peak hour</li>
<li>Check AC units — most common spike cause</li>
<li>15% reduction saves <b>Rs {cost_v*0.15:.0f}</b>/month</li>
</ul></div></div>
<div class="ftr">Smart Energy AI Dashboard · {datetime.now().strftime('%d %b %Y')} · Do not reply</div>
</div></body></html>"""

def send_email(sender, password, receivers, subject, html_body, csv_data=None, csv_name="report.csv"):
    try:
        msg = MIMEMultipart("alternative")
        msg['From']=sender; msg['To']=", ".join(receivers); msg['Subject']=subject
        msg.attach(MIMEText(html_body,'html'))
        if csv_data:
            part=MIMEBase('application','octet-stream'); part.set_payload(csv_data.encode())
            encoders.encode_base64(part); part.add_header('Content-Disposition',f'attachment; filename="{csv_name}"')
            msg.attach(part)
        ctx=ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com",465,context=ctx) as s:
            s.login(sender,password); s.sendmail(sender,receivers,msg.as_string())
        return True,"✅ Email sent!"
    except smtplib.SMTPAuthenticationError: return False,"❌ Auth failed. Use Gmail App Password."
    except Exception as e: return False,f"❌ Error: {str(e)}"

# UI
with st.expander("⚙️ Gmail Setup (one time only)"):
    st.markdown("1. Go to myaccount.google.com → Security\n2. Enable 2-Step Verification\n3. Search 'App Passwords' → Mail → Generate 16-char code\n4. Paste below (no spaces)")

st.markdown("---"); st.subheader("✉️ Configuration")
ec1, ec2 = st.columns(2)
s_email  = ec1.text_input("📧 Your Gmail", placeholder="yourname@gmail.com", key="sender_email")
s_pass   = ec2.text_input("🔑 App Password (16 chars)", type="password", key="sender_password")
r_input  = st.text_input("📬 Send To", placeholder="manager@company.com, ceo@company.com", key="receiver_emails")

st.markdown("---"); st.subheader("⚙️ Alert Settings")
as1, as2, as3 = st.columns(3)
threshold_kwh  = as1.number_input("⚡ Threshold (kWh)", min_value=0.1, max_value=10000.0,
                                   value=float(round(total_energy*0.8,1)), step=10.0)
alert_type_sel = as2.selectbox("🔔 Alert Type", ["Threshold Exceeded","Anomaly Detected","Both"])
include_csv    = as3.checkbox("📎 Attach CSV", value=True)

threshold_exceeded = total_energy > threshold_kwh
st.markdown("---"); st.subheader("📊 Current Status")
s1,s2,s3,s4 = st.columns(4)
s1.metric("⚡ Current",   f"{total_energy:.2f} kWh")
s2.metric("🎯 Threshold", f"{threshold_kwh:.2f} kWh")
s3.metric("📊 Status",    "🚨 EXCEEDED" if threshold_exceeded else "✅ NORMAL")
s4.metric("⚠️ Anomalies", str(len(anomalies)))
if threshold_exceeded: st.error(f"🚨 Exceeded by {total_energy-threshold_kwh:.2f} kWh = Rs {(total_energy-threshold_kwh)*rate:.2f} extra")
else: st.success(f"✅ {threshold_kwh-total_energy:.2f} kWh below threshold")
st.progress(min(total_energy/threshold_kwh, 1.0))

st.markdown("---"); st.subheader("👁️ Email Preview")
alert_t      = "threshold" if alert_type_sel=="Threshold Exceeded" else "anomaly"
preview_html = build_html_email(
    st.session_state.email or "user@company.com", selected_user, selected_month_name,
    total_energy, avg_energy, max_energy, cost, co2, peak_hour, score,
    threshold_kwh, len(anomalies), rate, alert_t
)
st.components.v1.html(preview_html, height=580, scrolling=True)

st.markdown("---"); st.subheader("🚀 Send Alert")
b1, b2, b3 = st.columns(3)
send_now   = b1.button("📧 Send Alert NOW", type="primary", use_container_width=True,
                        disabled=not(s_email and s_pass and r_input))
send_test  = b2.button("🧪 Send Test Email", use_container_width=True,
                        disabled=not(s_email and s_pass and r_input))
auto_btn   = b3.button("🔁 Auto-Alert: ON" if st.session_state.auto_alert else "🔁 Auto-Alert: OFF",
                        use_container_width=True)
if auto_btn: st.session_state.auto_alert = not st.session_state.auto_alert; st.rerun()

def do_send(is_test=False):
    if not s_email: st.error("Enter Gmail"); return
    if not s_pass:  st.error("Enter App Password"); return
    if not r_input: st.error("Enter receiver email"); return
    receivers = [e.strip() for e in r_input.split(",") if e.strip()]
    subj      = "🧪 TEST — Energy Alert" if is_test else f"🚨 ENERGY ALERT — {selected_user} | {selected_month_name}"
    html_body = build_html_email(s_email if is_test else st.session_state.email,
                                  selected_user, selected_month_name, total_energy, avg_energy,
                                  max_energy, cost, co2, peak_hour, score, threshold_kwh, len(anomalies), rate, alert_t)
    with st.spinner("Sending..."):
        ok, msg = send_email(s_email, s_pass, receivers, subj, html_body,
                             filtered_df.to_csv(index=False) if include_csv else None,
                             f"energy_{selected_user}_{selected_month_name}.csv")
    if ok:
        st.success(f"✅ Sent to: {', '.join(receivers)}")
        if "alert_log" not in st.session_state: st.session_state.alert_log = []
        st.session_state.alert_log.append({"Time":datetime.now().strftime("%d-%b %H:%M"),"Type":"Test" if is_test else alert_type_sel,"To":", ".join(receivers),"kWh":f"{total_energy:.2f}","Status":"✅ Sent"})
    else:
        st.error(msg)
        if "Auth" in msg or "Password" in msg:
            st.info("💡 Google Account → Security → App Passwords → Generate 16-char code")

if send_now:  do_send(False)
if send_test: do_send(True)

if st.session_state.alert_log:
    st.markdown("---"); st.subheader("📋 Alert History")
    st.dataframe(st.session_state.alert_log[::-1], use_container_width=True)
    if st.button("🗑️ Clear History"): st.session_state.alert_log=[]; st.rerun()
