import streamlit as st
import pandas as pd
import numpy as np
import pickle
import os

# ======================================================
# PAGE CONFIG — must be first
# ======================================================
st.set_page_config(
    page_title="⚡ Energy AI Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Apply global dark theme immediately ──────────────
from utils.theme import apply_global_theme
apply_global_theme()

# ======================================================
# USER DATABASE
# ======================================================
USER_DB = {
    "superadmin@company.com": {
        "password": "super123", "role": "superadmin",
        "name": "Super Admin",  "sites": ["all"], "dept": "HQ"
    },
    "admin@company.com": {
        "password": "admin123", "role": "admin",
        "name": "Admin User",   "sites": ["Site A","Site B","Site C"], "dept": "Operations"
    },
    "manager@company.com": {
        "password": "mgr123",   "role": "manager",
        "name": "Energy Manager","sites": ["Site A","Site B"], "dept": "Energy Dept"
    },
    "operator@company.com": {
        "password": "op123",    "role": "operator",
        "name": "Floor Operator","sites": ["Site A"], "dept": "Production"
    },
    "viewer@company.com": {
        "password": "view123",  "role": "viewer",
        "name": "Guest Viewer", "sites": ["Site A"], "dept": "Finance"
    },
}

# ======================================================
# ROLE PERMISSIONS — shared across all pages
# ======================================================
ROLE_PERMISSIONS = {
    "superadmin": {
        "view_analysis":True,"view_cost":True,"view_prediction":True,
        "view_anomaly":True,"view_insights":True,"view_raw_data":True,
        "download_report":True,"view_all_users":True,"manage_users":True,
        "change_rate":True,"view_all_sites":True,"view_waste":True,
        "view_forecast":True,"view_optimize":True,"view_devices":True,
        "export_excel":True,"view_carbon":True,
    },
    "admin": {
        "view_analysis":True,"view_cost":True,"view_prediction":True,
        "view_anomaly":True,"view_insights":True,"view_raw_data":True,
        "download_report":True,"view_all_users":True,"manage_users":False,
        "change_rate":True,"view_all_sites":True,"view_waste":True,
        "view_forecast":True,"view_optimize":True,"view_devices":True,
        "export_excel":True,"view_carbon":True,
    },
    "manager": {
        "view_analysis":True,"view_cost":True,"view_prediction":True,
        "view_anomaly":True,"view_insights":True,"view_raw_data":True,
        "download_report":True,"view_all_users":False,"manage_users":False,
        "change_rate":False,"view_all_sites":False,"view_waste":True,
        "view_forecast":True,"view_optimize":True,"view_devices":True,
        "export_excel":True,"view_carbon":True,
    },
    "operator": {
        "view_analysis":True,"view_cost":False,"view_prediction":True,
        "view_anomaly":True,"view_insights":False,"view_raw_data":True,
        "download_report":False,"view_all_users":False,"manage_users":False,
        "change_rate":False,"view_all_sites":False,"view_waste":True,
        "view_forecast":False,"view_optimize":False,"view_devices":True,
        "export_excel":False,"view_carbon":False,
    },
    "viewer": {
        "view_analysis":True,"view_cost":False,"view_prediction":False,
        "view_anomaly":False,"view_insights":False,"view_raw_data":False,
        "download_report":False,"view_all_users":False,"manage_users":False,
        "change_rate":False,"view_all_sites":False,"view_waste":True,
        "view_forecast":False,"view_optimize":False,"view_devices":False,
        "export_excel":False,"view_carbon":False,
    },
}

ROLE_COLORS = {
    "superadmin":"🔴","admin":"🟠","manager":"🟡",
    "operator":"🟢","viewer":"🔵"
}
ROLE_LABELS = {
    "superadmin":"Super Admin","admin":"Admin",
    "manager":"Energy Manager","operator":"Operator","viewer":"Viewer"
}

# ======================================================
# SAFE CACHE RESET — clears old flat-format users
# ======================================================
def _safe_reset():
    users = st.session_state.get("users", {})
    if users:
        first = list(users.values())[0]
        if isinstance(first, str):
            st.session_state.clear()
            st.rerun()
_safe_reset()

# ======================================================
# SESSION STATE INIT
# ======================================================
for key, val in {
    "logged_in":    False,
    "email":        "",
    "role":         "",
    "user_name":    "",
    "user_sites":   [],
    "user_dept":    "",
    "chat_history": [],
    "quick_question": "",
    "auto_alert":   False,
    "alert_log":    [],
    "live_history": [],
    "live_refresh_count": 0,
    "users":        USER_DB,
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ======================================================
# HELPER FUNCTIONS — available to all pages via import
# ======================================================
def can(permission: str) -> bool:
    role = st.session_state.get("role", "viewer")
    return ROLE_PERMISSIONS.get(role, {}).get(permission, False)

def locked_message(feature: str):
    role = st.session_state.get("role", "viewer")
    st.warning(
        f"🔒 **Access Restricted** — Your role "
        f"({ROLE_LABELS.get(role, role)}) does not have permission "
        f"to view **{feature}**. Contact your administrator."
    )

def require_login():
    if not st.session_state.get("logged_in", False):
        st.warning("⚠️ Please login first from the Home page.")
        st.page_link("app.py", label="← Go to Login", icon="🔐")
        st.stop()

@st.cache_resource  # model stays in memory — never reloaded between reruns
def _load_model():
    BASE_DIR   = os.path.dirname(__file__)
    model_path = os.path.join(BASE_DIR, "model.pkl")
    return pickle.load(open(model_path, "rb"))

@st.cache_data(ttl=3600)  # CSV loaded once per hour — not on every click
def _load_df():
    BASE_DIR  = os.path.dirname(__file__)
    data_path = os.path.join(BASE_DIR, "..", "data", "cleaned_energy.csv")
    df = pd.read_csv(data_path, usecols=['LCLid','hour','day','month','weekday','energy'])
    # ✅ FIX: reset index on load so base data always has clean 0,1,2... index
    df = df.reset_index(drop=True)
    return df

def load_data():
    return _load_model(), _load_df()

def show_sidebar(df):
    role_icon  = ROLE_COLORS.get(st.session_state.role, "⚪")
    role_label = ROLE_LABELS.get(st.session_state.role, st.session_state.role)

    st.sidebar.markdown(f"""
    <div style='background:#1e2a35;border-radius:10px;padding:12px 14px;
                margin-bottom:12px;border:1px solid #2e3d4d;'>
      <div style='font-size:13px;color:#aaa;margin-bottom:4px;'>Logged in as</div>
      <div style='font-size:15px;font-weight:600;color:#fff;'>
        {st.session_state.user_name}
      </div>
      <div style='font-size:12px;color:#aaa;'>{st.session_state.email}</div>
      <div style='margin-top:8px;display:flex;gap:8px;align-items:center;'>
        <span style='background:#185FA5;color:#fff;font-size:11px;
                     padding:3px 10px;border-radius:20px;font-weight:500;'>
          {role_icon} {role_label}
        </span>
        <span style='font-size:11px;color:#aaa;'>{st.session_state.user_dept}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    if st.sidebar.button("🚪 Logout", use_container_width=True, key="logout_btn"):
        for k in ["logged_in","email","role","user_name",
                  "user_sites","user_dept","chat_history","quick_question"]:
            st.session_state[k] = (
                False if isinstance(st.session_state[k], bool) else
                []    if isinstance(st.session_state[k], list) else ""
            )
        st.rerun()

    st.sidebar.markdown("## ⚙️ Control Panel")

    month_map = {
        1:"January",2:"February",3:"March",4:"April",
        5:"May",6:"June",7:"July",8:"August",
        9:"September",10:"October",11:"November",12:"December"
    }

    # Guard: if df doesn't have a 'month' column, default to month 1
    if 'month' in df.columns:
        available_months = sorted(df['month'].unique())
    else:
        available_months = [1]

    selected_month_name = st.sidebar.selectbox(
        "Select Month",
        [month_map[m] for m in available_months]
    )
    selected_month = {v: k for k, v in month_map.items()}[selected_month_name]

    # Guard: if df doesn't have LCLid, create a default user list
    if 'LCLid' in df.columns:
        user_list = df['LCLid'].unique()
    else:
        user_list = ["Default_User"]

    selected_user = st.sidebar.selectbox("Select User", user_list)

    if can("change_rate"):
        rate = st.sidebar.number_input("⚡ Rate (Rs/kWh)", value=8)
    else:
        rate = 8
        st.sidebar.info("⚡ Rate: Rs 8/kWh (fixed)")

    # ✅ CRITICAL FIX: reset index BEFORE building mask
    # Prevents "Unalignable boolean Series" IndexingError when
    # an uploaded CSV has a non-contiguous or mismatched index
    df = df.reset_index(drop=True)

    # Build mask using .values to make it index-independent
    mask = pd.Series([True] * len(df), index=df.index)
    if 'month' in df.columns:
        mask = mask & (df['month'] == selected_month)
    if 'LCLid' in df.columns:
        mask = mask & (df['LCLid'] == selected_user)

    filtered_df = df[mask].reset_index(drop=True)   # ✅ FIX: reset filtered result too

    perm    = ROLE_PERMISSIONS[st.session_state.role]
    allowed = sum(1 for v in perm.values() if v)
    st.sidebar.markdown(f"""
    <div style='background:#1e2a35;border:1px solid #2e3d4d;border-radius:8px;
                padding:8px 12px;margin-top:12px;font-size:12px;color:#aaa;'>
      {role_icon} <b style='color:#fff;'>{role_label}</b>
      &nbsp;·&nbsp; {allowed}/{len(perm)} features unlocked
    </div>
    """, unsafe_allow_html=True)

    return selected_month, selected_month_name, selected_user, rate, filtered_df

def show_chatbot(total_energy, cost, peak_hour, anomalies, rate,
                 selected_month_name, role_label):
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🤖 Energy Assistant")
    st.sidebar.markdown("""
    <style>
    .msg-bot  {background:#1e2a35;color:#e0e0e0;padding:9px 13px;border-radius:4px 14px 14px 14px;font-size:13px;margin-bottom:4px;line-height:1.5;}
    .msg-user {background:#185FA5;color:#fff;padding:9px 13px;border-radius:14px 4px 14px 14px;font-size:13px;margin-bottom:4px;text-align:right;line-height:1.5;}
    .t-muted  {font-size:10px;color:#555;margin-bottom:6px;}
    .t-muted-r{font-size:10px;color:#555;margin-bottom:6px;text-align:right;}
    .chat-body{background:#161e27;border:1px solid #2e3d4d;border-radius:0 0 10px 10px;
               padding:12px;min-height:100px;max-height:180px;overflow-y:auto;}
    </style>
    """, unsafe_allow_html=True)

    st.sidebar.markdown("""
    <div style='background:#1e2a35;border-radius:10px 10px 0 0;padding:10px 14px;
                border:1px solid #2e3d4d;display:flex;align-items:center;gap:10px;'>
      <div style='width:9px;height:9px;border-radius:50%;background:#1D9E75;'></div>
      <div>
        <div style='font-weight:600;font-size:14px;color:#fff;'>Energy AI Assistant</div>
        <div style='font-size:11px;color:#888;'>Ask anything</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    chat_html = '<div class="chat-body">'
    if not st.session_state.chat_history:
        chat_html += '<div class="msg-bot">Hi! Ask me about energy data or saving tips.</div>'
        chat_html += '<div class="t-muted">just now</div>'
    else:
        for m in st.session_state.chat_history[-4:]:
            if m["role"] == "user":
                chat_html += f'<div class="msg-user">{m["content"]}</div><div class="t-muted-r">you</div>'
            else:
                chat_html += f'<div class="msg-bot">{m["content"]}</div><div class="t-muted">assistant</div>'
    chat_html += '</div>'
    st.sidebar.markdown(chat_html, unsafe_allow_html=True)

    user_input    = st.sidebar.text_input("", placeholder="Ask...",
                                           key="chat_input_box",
                                           label_visibility="collapsed")
    sc1, sc2      = st.sidebar.columns([3, 1])
    send_clicked  = sc1.button("Send 💬", use_container_width=True, key="send_btn")
    clear_clicked = sc2.button("🗑️",      use_container_width=True, key="clear_btn")

    final_input = ""
    if send_clicked and user_input.strip():
        final_input = user_input.strip()
    elif st.session_state.quick_question:
        final_input = st.session_state.quick_question
        st.session_state.quick_question = ""

    if final_input:
        st.session_state.chat_history.append({"role":"user","content":final_input})
        context = (
            f"Energy Analytics Assistant. Role: {role_label}. "
            f"Month: {selected_month_name}, Total: {total_energy:.2f} kWh, "
            f"Cost: Rs {cost:.2f}, Peak: {peak_hour}:00, "
            f"Anomalies: {len(anomalies)}. Reply in 2-3 sentences."
        )
        try:
            import anthropic
            client   = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
            response = client.messages.create(
                model="claude-sonnet-4-20250514", max_tokens=200,
                system=context,
                messages=[{"role":h["role"],"content":h["content"]}
                          for h in st.session_state.chat_history]
            )
            bot_reply = response.content[0].text
        except Exception:
            q = final_input.lower()
            if any(w in q for w in ["cost","bill","money"]):
                bot_reply = f"Bill: Rs {cost:.2f} for {total_energy:.2f} kWh at Rs {rate}/kWh."
            elif any(w in q for w in ["peak","hour"]):
                bot_reply = f"Peak usage at {peak_hour}:00. Avoid 18:00-22:00."
            else:
                bot_reply = f"{selected_month_name}: {total_energy:.2f} kWh | Rs {cost:.2f} | Peak {peak_hour}:00"
        st.session_state.chat_history.append({"role":"assistant","content":bot_reply})
        st.rerun()

    if clear_clicked:
        st.session_state.chat_history = []
        st.rerun()


# ======================================================
# LOGIN PAGE
# ======================================================
def show_login():
    st.markdown("""
    <style>
    .login-card {
        background: rgba(30, 42, 53, 0.85);
        border: 1px solid #2e3d4d;
        border-radius: 16px;
        padding: 32px;
        backdrop-filter: blur(10px);
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<h1 style='text-align:center;color:#fff;'>🔐 Energy AI Dashboard — Secure Login</h1>",
                unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#aaa;margin-bottom:2rem;'>Enter your credentials to access the dashboard</p>",
                unsafe_allow_html=True)

    col_l, col_r = st.columns(2)

    with col_l:
        st.markdown("### Login")
        email    = st.text_input("📧 Email")
        password = st.text_input("🔑 Password", type="password")

        if st.button("🚀 Login", use_container_width=True):
            email = email.strip().lower()
            users = st.session_state.users
            if email in users and users[email]["password"] == password.strip():
                u = users[email]
                st.session_state.logged_in  = True
                st.session_state.email      = email
                st.session_state.role       = u["role"]
                st.session_state.user_name  = u["name"]
                st.session_state.user_sites = u["sites"]
                st.session_state.user_dept  = u["dept"]
                st.success(f"✅ Welcome, {u['name']}!")
                st.rerun()
            else:
                st.error("❌ Invalid email or password")

    with col_r:
        st.markdown("### Demo Accounts")
        st.dataframe(pd.DataFrame({
            "Role":     ["Super Admin","Admin","Manager","Operator","Viewer"],
            "Email":    ["superadmin@company.com","admin@company.com",
                         "manager@company.com","operator@company.com","viewer@company.com"],
            "Password": ["super123","admin123","mgr123","op123","view123"],
            "Access":   ["Full + Users","Full","Analysis","No cost","Read-only"],
        }), use_container_width=True, hide_index=True)


# ======================================================
# HOME PAGE
# ======================================================
def show_home():
    st.markdown("<h1 style='text-align:center;'>⚡ Smart Energy AI Dashboard</h1>",
                unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align:center;color:#aaa;margin-bottom:1.5rem;'>"
        "AI-based Energy Analysis, Prediction & Optimization"
        "</p>",
        unsafe_allow_html=True
    )

    st.markdown("---")
    st.markdown("### 📋 Navigate to a Feature")

    pages = [
        ("📊", "Analysis",       "Energy trends, heatmap, KPIs",              "pages/1_Analysis.py"),
        ("🔮", "Prediction",     "ML-based energy forecasting",               "pages/2_Prediction.py"),
        ("⚠️", "Anomaly",        "Detect unusual consumption spikes",         "pages/3_Anomaly.py"),
        ("📄", "Data",           "Raw data, CSV/Excel download",              "pages/4_Data.py"),
        ("👥", "Users",          "Role-based user management",                "pages/5_Users.py"),
        ("📧", "Email Alerts",   "Auto-send alerts on threshold breach",      "pages/6_Email_Alerts.py"),
        ("🗺️", "Multi-Site Map", "India map with all site statuses",          "pages/7_Multisite_Map.py"),
        ("⚡", "Live Monitor",   "Real-time gauge charts & auto-refresh",     "pages/8_Live_Monitor.py"),
        ("🏆", "Leaderboard",    "User efficiency rankings with medals",      "pages/9_Leaderboard.py"),
    ]

    cols = st.columns(3)
    for i, (icon, name, desc, path) in enumerate(pages):
        with cols[i % 3]:
            st.markdown(f"""
            <div style='background:#1e2a35;border:1px solid #2e3d4d;
                        border-radius:12px;padding:16px;margin-bottom:12px;
                        text-align:center;transition:all 0.2s;'>
              <div style='font-size:32px;margin-bottom:8px;'>{icon}</div>
              <div style='font-size:15px;font-weight:600;color:#fff;
                          margin-bottom:6px;'>{name}</div>
              <div style='font-size:12px;color:#aaa;'>{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    role_icon  = ROLE_COLORS.get(st.session_state.role, "⚪")
    role_label = ROLE_LABELS.get(st.session_state.role, "")
    perm       = ROLE_PERMISSIONS[st.session_state.role]
    allowed    = sum(1 for v in perm.values() if v)

    sc1, sc2, sc3, sc4 = st.columns(4)
    sc1.metric("👤 Logged in as",  st.session_state.user_name)
    sc2.metric("🎭 Role",          f"{role_icon} {role_label}")
    sc3.metric("✅ Features",       f"{allowed}/{len(perm)} unlocked")
    sc4.metric("🏢 Dept",          st.session_state.user_dept)

    st.info("👈 Use the **sidebar** to navigate between pages, or click the cards above.")


# ======================================================
# MAIN ENTRY POINT
# ======================================================
if not st.session_state.logged_in:
    show_login()
else:
    show_home()
