import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, ROLE_LABELS, ROLE_COLORS, ROLE_PERMISSIONS
import pandas as pd

st.set_page_config(page_title="👥 Users", layout="wide")
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()

st.markdown("<style>[data-testid='stAppViewContainer']{background:linear-gradient(to right,#0f2027,#203a43,#2c5364);color:white;}</style>", unsafe_allow_html=True)

require_login()
_, df = load_data()
show_sidebar(df)

st.markdown("<h1>👥 User Management</h1>", unsafe_allow_html=True)

if not can("view_all_users"):
    locked_message("User Management"); st.stop()

# Current users table
st.subheader("📋 Current Users")
users_list = []
for email, info in st.session_state.users.items():
    users_list.append({
        "Name":  info["name"],
        "Email": email,
        "Role":  f"{ROLE_COLORS.get(info['role'],'')} {ROLE_LABELS.get(info['role'],info['role'])}",
        "Dept":  info["dept"],
        "Sites": ", ".join(info["sites"]),
    })
st.dataframe(pd.DataFrame(users_list), use_container_width=True, hide_index=True)

# Permissions matrix
st.markdown("---")
st.subheader("🔐 Permissions Matrix")
perm_rows = []
for feat, lbl in [
    ("view_analysis","View Analysis"),("view_cost","View Cost/Bill"),
    ("view_prediction","View Prediction"),("view_anomaly","View Anomalies"),
    ("view_raw_data","View Raw Data"),("download_report","Download Reports"),
    ("export_excel","Export Excel"),("change_rate","Change Rate"),
    ("view_all_users","View Users"),("manage_users","Add/Delete Users"),
    ("view_waste","Waste Analysis"),("view_forecast","Forecasting"),
    ("view_optimize","Optimization"),("view_devices","Device Tracker"),
    ("view_carbon","Carbon Report"),
]:
    row = {"Feature": lbl}
    for role in ["superadmin","admin","manager","operator","viewer"]:
        row[ROLE_LABELS[role]] = "✅" if ROLE_PERMISSIONS[role].get(feat) else "🔒"
    perm_rows.append(row)
st.dataframe(pd.DataFrame(perm_rows), use_container_width=True, hide_index=True)

# Add user
if can("manage_users"):
    st.markdown("---")
    st.subheader("➕ Add New User")
    nc1, nc2 = st.columns(2)
    new_name  = nc1.text_input("Full Name")
    new_email = nc2.text_input("Email Address")
    new_pw    = nc1.text_input("Password", type="password")
    new_role  = nc2.selectbox("Role", ["admin","manager","operator","viewer"])
    new_dept  = nc1.text_input("Department")
    new_sites = st.multiselect("Allowed Sites",
                               ["Site A","Site B","Site C","Site D"],
                               default=["Site A"])
    if st.button("➕ Create User"):
        if new_email and new_pw and new_name:
            if new_email in st.session_state.users:
                st.error("Email already exists")
            else:
                st.session_state.users[new_email] = {
                    "password": new_pw, "role": new_role,
                    "name": new_name, "sites": new_sites,
                    "dept": new_dept or "N/A"
                }
                st.success(f"✅ User {new_name} ({new_role}) created!")
                st.rerun()
        else:
            st.error("Fill Name, Email and Password")

    st.markdown("---")
    st.subheader("🗑️ Remove User")
    deletable = [e for e in st.session_state.users if e != st.session_state.email]
    if deletable:
        del_email = st.selectbox("Select user to remove", deletable)
        if st.button("🗑️ Delete User", type="primary"):
            del st.session_state.users[del_email]
            st.success(f"{del_email} removed.")
            st.rerun()
else:
    st.info("🔒 Only Super Admin can add or delete users.")
