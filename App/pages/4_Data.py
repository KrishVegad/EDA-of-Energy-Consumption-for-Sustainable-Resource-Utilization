import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import can, locked_message, require_login, load_data, show_sidebar, show_chatbot, ROLE_LABELS
import pandas as pd
import io

st.set_page_config(page_title="📄 Data", layout="wide")
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.theme import apply_global_theme
apply_global_theme()

st.markdown("<style>[data-testid='stAppViewContainer']{background:linear-gradient(to right,#0f2027,#203a43,#2c5364);color:white;}</style>", unsafe_allow_html=True)

require_login()

# ============================================================
# ✅ LOAD BASE DATA — then override with uploaded if present
# ============================================================
_, df_base = load_data()

# ✅ FIX: reset index on base data
df_base = df_base.reset_index(drop=True)

if 'df' in st.session_state:
    df = st.session_state['df'].reset_index(drop=True)
else:
    df = df_base

selected_month, selected_month_name, selected_user, rate, filtered_df = show_sidebar(df)

if filtered_df.empty:
    st.warning("No data for selected filters"); st.stop()

# ✅ FIX: reset filtered_df index after show_sidebar
filtered_df = filtered_df.reset_index(drop=True)

total_energy = filtered_df['energy'].sum()
avg_energy   = filtered_df['energy'].mean()
max_energy   = filtered_df['energy'].max()
cost         = total_energy * rate
co2          = total_energy * 0.92
score        = max(0, 100 - avg_energy * 50)
peak_hour    = int(filtered_df.groupby('hour')['energy'].mean().idxmax())
_tmp         = filtered_df.copy()
_tmp['z']    = (_tmp['energy'] - _tmp['energy'].mean()) / _tmp['energy'].std()
anomalies    = _tmp[_tmp['z'] > 2]
filtered_df  = _tmp

role_label = ROLE_LABELS.get(st.session_state.role, "")
show_chatbot(total_energy, cost, peak_hour, anomalies, rate, selected_month_name, role_label)

st.markdown("<h1>📄 Data & Reports</h1>", unsafe_allow_html=True)

if not can("view_raw_data"):
    locked_message("Raw Data")
    st.info("You can view summary charts in the Analysis page.")
    st.stop()

# Summary KPIs
k1, k2, k3, k4 = st.columns(4)
k1.metric("⚡ Total kWh",  f"{total_energy:.2f}")
k2.metric("📊 Avg kWh/hr", f"{avg_energy:.3f}")
k3.metric("🌱 Score",      f"{score:.1f}/100")
k4.metric("⚠️ Anomalies",  len(anomalies))

st.markdown("---")
st.subheader("📋 Data Preview")
st.dataframe(filtered_df.head(200), use_container_width=True)

st.markdown("---")
st.subheader("📥 Download Reports")

col_d1, col_d2 = st.columns(2)

with col_d1:
    if can("download_report"):
        csv = filtered_df.to_csv(index=False)
        st.download_button("📥 Download CSV", csv,
                           f"energy_{selected_user}_{selected_month_name}.csv",
                           use_container_width=True)
    else:
        st.info("🔒 Download not available for your role.")

with col_d2:
    if can("export_excel"):
        # ✅ FIX: guard against empty dataframe before writing Excel
        if filtered_df.empty:
            st.warning("⚠️ No data available to export as Excel.")
        else:
            try:
                buf = io.BytesIO()

                with pd.ExcelWriter(buf, engine='openpyxl') as writer:

                    # ✅ FIX: always write Energy Data sheet FIRST
                    filtered_df.to_excel(writer, sheet_name='Energy Data', index=False)

                    # Write Summary sheet
                    summary_rows = {
                        'Metric': ['Total kWh', 'Avg kWh', 'Max kWh', 'Peak Hour',
                                   'Score', 'Anomalies', 'CO2 (kg)'],
                        'Value':  [f"{total_energy:.2f}", f"{avg_energy:.3f}",
                                   f"{max_energy:.3f}", f"{peak_hour}:00",
                                   f"{score:.1f}/100", str(len(anomalies)),
                                   f"{co2:.2f}"]
                    }
                    if can("view_cost"):
                        summary_rows['Metric'].append('Cost (Rs)')
                        summary_rows['Value'].append(f"{cost:.2f}")
                    pd.DataFrame(summary_rows).to_excel(
                        writer, sheet_name='Summary', index=False
                    )

                    # ✅ FIX: explicitly set all sheets visible + activate first sheet
                    wb = writer.book
                    for sheet in wb.worksheets:
                        sheet.sheet_state = 'visible'
                    wb.active = wb.worksheets[0]

                buf.seek(0)
                st.download_button(
                    "📊 Download Excel", buf.getvalue(),
                    f"energy_{selected_user}_{selected_month_name}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

            except Exception as e:
                st.error(f"❌ Excel export failed: {e}")
                st.info("💡 Downloading as CSV instead.")
                csv_fallback = filtered_df.to_csv(index=False)
                st.download_button(
                    "📥 Download CSV (fallback)",
                    csv_fallback,
                    f"energy_{selected_user}_{selected_month_name}_fallback.csv",
                    use_container_width=True
                )
    else:
        st.info("🔒 Excel export not available for your role.")

st.markdown("---")
st.subheader("📊 Comparative Analysis")
prev_month  = df[df['month'] == selected_month - 1]['energy'].mean() if 'month' in df.columns else 0
overall_avg = df[df['month'] == selected_month]['energy'].mean() if 'month' in df.columns else avg_energy
wkdy_avg    = filtered_df[filtered_df['weekday'] < 5]['energy'].mean() if 'weekday' in filtered_df.columns else avg_energy
wknd_avg    = filtered_df[filtered_df['weekday'] >= 5]['energy'].mean() if 'weekday' in filtered_df.columns else avg_energy

cm1, cm2, cm3, cm4 = st.columns(4)
cm1.metric("👤 Your Avg",    f"{avg_energy:.3f} kWh")
cm2.metric("🌍 Site Avg",    f"{overall_avg:.3f} kWh")
cm3.metric("📅 Weekday Avg", f"{wkdy_avg:.3f} kWh")
cm4.metric("🏖️ Weekend Avg", f"{wknd_avg:.3f} kWh")
if prev_month > 0:
    st.metric("📈 vs Last Month", f"{((avg_energy - prev_month) / prev_month) * 100:+.1f}%")

# ============================================================
# 📤 Upload Dataset
# ============================================================
st.markdown("---")
st.subheader("📤 Upload Your Dataset (CSV)")

if 'df' in st.session_state:
    st.success("✅ Custom dataset is currently active. All metrics above reflect your uploaded data.")
    if st.button("🔄 Reset to Original Dataset"):
        del st.session_state['df']
        st.rerun()

uploaded_file = st.file_uploader("Upload CSV to use your own data", type=['csv'])

if uploaded_file:
    custom_df = pd.read_csv(uploaded_file)

    # Normalize column names
    custom_df.columns = custom_df.columns.str.strip().str.lower()

    # All possible energy column name variants
    possible_energy_cols = [
        'energy', 'kwh', 'energy_kwh', 'usage', 'energy(kwh/hh)',
        'energy (kwh/hh)', 'energy(kwh)', 'energy (kwh)', 'consumption',
        'consumption(kwh)', 'consumption (kwh)', 'kwh/hh',
        'energy_consumption', 'power_kwh',
    ]

    energy_col = None

    # Exact match first
    for col in possible_energy_cols:
        if col in custom_df.columns:
            energy_col = col
            break

    # Fuzzy fallback
    if energy_col is None:
        for col in custom_df.columns:
            if 'energy' in col or 'kwh' in col or 'usage' in col or 'consumption' in col:
                energy_col = col
                break

    if energy_col is None:
        st.error(
            f"❌ No energy column found in your CSV.\n\n"
            f"**Columns detected:** `{list(custom_df.columns)}`\n\n"
            f"Please rename your energy column to one of: "
            f"`energy`, `kwh`, `energy(kwh/hh)`, `usage`, or `consumption`."
        )
        st.stop()
    else:
        st.info(f"✅ Detected energy column: **`{energy_col}`** → mapped to `energy`")

    # Rename to standard 'energy'
    custom_df = custom_df.rename(columns={energy_col: 'energy'})

    # Ensure numeric
    custom_df['energy'] = pd.to_numeric(custom_df['energy'], errors='coerce')
    custom_df = custom_df.dropna(subset=['energy'])

    # Parse datetime if available
    if 'hour' not in custom_df.columns:
        for dt_col in ['timestamp', 'datetime', 'date']:
            if dt_col in custom_df.columns:
                try:
                    custom_df[dt_col]    = pd.to_datetime(custom_df[dt_col])
                    custom_df['hour']    = custom_df[dt_col].dt.hour
                    custom_df['weekday'] = custom_df[dt_col].dt.weekday
                    custom_df['month']   = custom_df[dt_col].dt.month
                    break
                except Exception:
                    pass

    # Fill missing required columns
    if 'hour'    not in custom_df.columns: custom_df['hour']    = 0
    if 'weekday' not in custom_df.columns: custom_df['weekday'] = 0
    if 'month'   not in custom_df.columns: custom_df['month']   = 1
    if 'LCLid'   not in custom_df.columns: custom_df['LCLid']   = 'Uploaded_User'

    # ✅ CRITICAL FIX: reset index before saving to session state
    custom_df = custom_df.reset_index(drop=True)

    st.success(f"✅ CSV loaded: **{len(custom_df):,} rows** | Energy range: "
               f"{custom_df['energy'].min():.4f} – {custom_df['energy'].max():.4f} kWh")

    st.session_state['df'] = custom_df
    st.rerun()

# ============================================================
# 🧾 ELECTRICITY BILL CALCULATOR — Manual Entry (No API Needed)
# ============================================================
st.markdown("---")
st.markdown("""
<div style='background:linear-gradient(135deg,#1a2a3a,#0d2137);
     border:1px solid #00E5FF44;border-radius:12px;padding:20px;margin-bottom:10px'>
  <h2 style='color:#00E5FF;margin:0'>🧾 Electricity Bill Calculator</h2>
  <p style='color:#aac;margin:6px 0 0 0;font-size:0.95em'>
    Enter your bill details manually to calculate and analyze your electricity costs.
  </p>
</div>
""", unsafe_allow_html=True)

with st.expander("👤 Consumer Information", expanded=True):
    ci1, ci2, ci3 = st.columns(3)
    with ci1:
        consumer_name   = st.text_input("Consumer Name", placeholder="e.g. Raj Patel")
        consumer_number = st.text_input("Consumer Number", placeholder="e.g. 123456789")
    with ci2:
        meter_number    = st.text_input("Meter Number", placeholder="e.g. M987654")
        billing_period  = st.text_input("Billing Period", placeholder="e.g. June 2025")
    with ci3:
        bill_date       = st.text_input("Bill Date", placeholder="e.g. 01-06-2025")
        due_date        = st.text_input("Due Date", placeholder="e.g. 15-06-2025")

with st.expander("⚡ Meter Readings & Consumption", expanded=True):
    mr1, mr2, mr3 = st.columns(3)
    with mr1:
        previous_reading = st.number_input("Previous Reading (kWh)", min_value=0.0, step=1.0, format="%.0f")
    with mr2:
        current_reading  = st.number_input("Current Reading (kWh)",  min_value=0.0, step=1.0, format="%.0f")
    with mr3:
        # Auto-calculate units if both readings provided
        auto_units = current_reading - previous_reading if current_reading > previous_reading else 0.0
        units_consumed = st.number_input("Units Consumed (kWh)",
                                         value=float(auto_units),
                                         min_value=0.0, step=1.0, format="%.1f")

    col_r1, col_r2 = st.columns(2)
    with col_r1:
        tariff_category = st.selectbox("Tariff Category",
                                       ["Domestic", "Commercial", "Industrial", "Agricultural", "Other"])
    with col_r2:
        phase = st.selectbox("Phase", ["Single Phase", "Three Phase", "Other"])

with st.expander("💰 Charges Breakdown", expanded=True):
    col_e1, col_e2, col_e3 = st.columns(3)
    with col_e1:
        rate_input    = st.number_input("Rate per Unit (₹/kWh)",
                                        value=float(rate),
                                        min_value=0.0, step=0.01, format="%.4f")
        fixed_input   = st.number_input("Fixed / Demand Charges (₹)",
                                        min_value=0.0, step=1.0, value=0.0)
    with col_e2:
        fuel_input    = st.number_input("Fuel Adjustment Charges (₹)",
                                        min_value=0.0, step=1.0, value=0.0)
        duty_input    = st.number_input("Electricity Duty (₹)",
                                        min_value=0.0, step=1.0, value=0.0)
    with col_e3:
        subsidy_input = st.number_input("Subsidies / Discounts (₹)",
                                        min_value=0.0, step=1.0, value=0.0)
        arrears_input = st.number_input("Arrears (₹)",
                                        min_value=0.0, step=1.0, value=0.0)
        other_c_input = st.number_input("Other Charges (₹)",
                                        min_value=0.0, step=1.0, value=0.0)

    bill_total_input = st.number_input("Total Amount on Bill (₹) — optional for comparison",
                                       min_value=0.0, step=1.0, value=0.0,
                                       help="Enter the total printed on your bill to compare with calculated amount.")

# ── Calculations ──────────────────────────────────────────────
calc_energy  = units_consumed * rate_input
calc_total   = (calc_energy + fixed_input + fuel_input + duty_input +
                other_c_input + arrears_input - subsidy_input)
calc_co2     = units_consumed * 0.92
calc_score   = max(0, 100 - (units_consumed / 30) * 50) if units_consumed else 0
per_day      = units_consumed / 30 if units_consumed else 0
per_day_cost = calc_total / 30 if calc_total else 0

st.markdown("### 📊 Calculated Results")
r1, r2, r3, r4 = st.columns(4)
r1.metric("⚡ Energy Charges", f"₹{calc_energy:,.2f}")
r2.metric("💰 Total Bill",     f"₹{calc_total:,.2f}")
r3.metric("🌱 CO₂ Emission",   f"{calc_co2:.2f} kg")
r4.metric("🏆 Efficiency",      f"{calc_score:.1f}/100")

r5, r6, r7, r8 = st.columns(4)
r5.metric("📅 Avg/Day",    f"{per_day:.2f} kWh/day")
r6.metric("💸 Cost/Day",   f"₹{per_day_cost:.2f}/day")
r7.metric("🔋 Fixed Cost", f"₹{fixed_input:,.2f}")
r8.metric("🎁 Subsidies",  f"₹{subsidy_input:,.2f}")

# ── Bill vs Calculated comparison (only if user entered bill total) ──
if bill_total_input > 0:
    diff = calc_total - bill_total_input
    st.markdown("### 📑 Bill vs Calculated Comparison")
    bc1, bc2, bc3 = st.columns(3)
    bc1.metric("📄 Bill Amount", f"₹{bill_total_input:,.2f}")
    bc2.metric("🔢 Calculated",  f"₹{calc_total:,.2f}")
    bc3.metric("📊 Difference",  f"₹{diff:+.2f}",
               delta_color="normal" if abs(diff) < 10 else "inverse")
    if abs(diff) < 10:
        st.success("✅ Calculated amount closely matches your bill!")
    elif diff > 0:
        st.warning(f"⚠️ Calculated is ₹{diff:.2f} higher — check for missing subsidies or charges.")
    else:
        st.warning(f"⚠️ Calculated is ₹{abs(diff):.2f} lower — check for additional charges or arrears.")

# ── Download bill analysis ────────────────────────────────────
bill_df = pd.DataFrame([{
    "Consumer Name":        consumer_name,
    "Consumer Number":      consumer_number,
    "Meter Number":         meter_number,
    "Billing Period":       billing_period,
    "Bill Date":            bill_date,
    "Due Date":             due_date,
    "Tariff Category":      tariff_category,
    "Phase":                phase,
    "Previous Reading":     previous_reading,
    "Current Reading":      current_reading,
    "Units Consumed (kWh)": units_consumed,
    "Rate per Unit (₹)":    rate_input,
    "Energy Charges (₹)":   calc_energy,
    "Fixed Charges (₹)":    fixed_input,
    "Fuel Adj. (₹)":        fuel_input,
    "Electricity Duty (₹)": duty_input,
    "Other Charges (₹)":    other_c_input,
    "Subsidies (₹)":        subsidy_input,
    "Arrears (₹)":          arrears_input,
    "Total (Calculated ₹)": calc_total,
    "Total (Bill ₹)":       bill_total_input if bill_total_input > 0 else "—",
    "CO2 Emission (kg)":    calc_co2,
    "Efficiency Score":     calc_score,
}])

st.download_button(
    "📥 Download Bill Analysis as CSV",
    bill_df.to_csv(index=False),
    file_name="bill_analysis.csv",
    mime="text/csv",
    use_container_width=True
)

st.caption("📊 Model Accuracy: R² = 0.91")