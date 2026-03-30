"""
Page 13 — Smart Bill Scanner
Upload electricity bill image → Claude Vision extracts all details + AI savings tips.
Supports DGVCL, MGVCL, PGVCL, MSEDCL, BESCOM and most Indian DISCOMs.
"""

import streamlit as st
import pandas as pd
import base64, json, io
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
.bill-field{
    background:#1e2a35;border:1px solid #2e3d4d;
    border-radius:8px;padding:12px;
}
.bill-label{font-size:10px;color:#888;text-transform:uppercase;letter-spacing:0.4px;}
.bill-value{font-size:16px;font-weight:700;color:#fff;margin-top:2px;}
.ai-box{
    background:#0f1e2c;border-left:3px solid #1D9E75;
    border-radius:0 8px 8px 0;padding:14px 18px;
    font-size:13px;color:#ccc;line-height:1.8;
}
.upload-hint{
    background:#1e2a35;border:1px dashed #2e3d4d;
    border-radius:12px;padding:24px;text-align:center;
    color:#aaa;font-size:13px;
}
.success-banner{
    background:rgba(29,158,117,0.15);border:1px solid #1D9E75;
    border-radius:8px;padding:10px 14px;
    font-size:13px;color:#1D9E75;margin-bottom:12px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("## 📄 Smart Bill Scanner")
st.markdown(
    "<p style='color:#aaa;'>Upload your electricity bill image — "
    "AI reads and extracts all details instantly</p>",
    unsafe_allow_html=True
)

if not can("view_analysis"):
    locked_message("Smart Bill Scanner")
    st.stop()

# ── Supported DISCOMs info ───────────────────────────────────
with st.expander("ℹ️ Supported Bill Types"):
    cols = st.columns(5)
    for i, d in enumerate(["DGVCL","MGVCL","PGVCL","MSEDCL","BESCOM",
                            "BSES","TATA Power","CESC","APEPDCL","TNEB"]):
        with cols[i % 5]:
            st.markdown(
                f"<div style='background:#1e2a35;border-radius:6px;padding:6px 10px;"
                f"text-align:center;font-size:12px;color:#aaa;margin:2px;'>{d}</div>",
                unsafe_allow_html=True
            )

# ── Upload zone ──────────────────────────────────────────────
st.markdown("### 📤 Upload Bill")
uploaded_file = st.file_uploader(
    "Drop your electricity bill here",
    type=["jpg", "jpeg", "png", "pdf", "webp"],
    help="Supports JPG, PNG, PDF, WebP — Indian electricity bills from any DISCOM",
)

if not uploaded_file:
    st.markdown("""
    <div class="upload-hint">
      <div style="font-size:36px;margin-bottom:10px;">📄</div>
      <div style="font-size:15px;font-weight:600;color:#fff;margin-bottom:6px;">
        Upload your electricity bill
      </div>
      <div>Drag & drop or click Browse above</div>
      <div style="margin-top:8px;font-size:12px;color:#666;">
        The AI will extract: consumer name, account no., units consumed,
        amount due, due date, tariff, charges breakdown and more.
      </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Show image preview ───────────────────────────────────────
file_bytes = uploaded_file.read()
file_ext   = uploaded_file.name.split(".")[-1].lower()

col_img, col_info = st.columns([1, 2])

with col_img:
    if file_ext in ["jpg", "jpeg", "png", "webp"]:
        st.image(file_bytes, caption=uploaded_file.name, use_column_width=True)
    else:
        st.info(f"📎 {uploaded_file.name} ({len(file_bytes)//1024} KB)")
        st.markdown("*PDF preview not shown — AI will still read it.*")

with col_info:
    st.markdown(
        f'<div class="success-banner">✓ File uploaded: <b>{uploaded_file.name}</b> '
        f'({len(file_bytes)//1024} KB)</div>',
        unsafe_allow_html=True
    )
    st.markdown("**Click the button below to scan with AI →**")

# ── Scan button ──────────────────────────────────────────────
scan_col, _ = st.columns([1, 2])
with scan_col:
    scan_clicked = st.button("🔍 Scan Bill with AI", use_container_width=True, type="primary")

if not scan_clicked:
    st.stop()

# ── Call Claude Vision API ───────────────────────────────────
BILL_FIELDS = [
    "Consumer Name", "Account No.", "Consumer No.", "Billing Period",
    "Bill Date", "Due Date", "Units Consumed", "Amount Due",
    "Sanctioned Load", "Connected Load", "Tariff Category",
    "Fixed Charges", "Energy Charges", "Taxes & Duties",
    "DISCOM / Utility", "Meter No.", "Reading (Previous)", "Reading (Current)",
    "Power Factor", "Arrears",
]

EXTRACT_PROMPT = f"""You are an expert OCR and data extraction AI for Indian electricity bills.
Extract ALL visible information from this electricity bill image.

Return ONLY valid JSON (no markdown, no explanation) with these exact keys:
{json.dumps({k: "" for k in BILL_FIELDS}, indent=2)}

Rules:
- Use null for fields not found/visible in the bill
- Keep original formatting for amounts (e.g. "₹2,340" or "Rs 2340")
- For Units Consumed, include unit (e.g. "284 kWh")
- For dates use DD-MM-YYYY format
- If you see additional important fields not listed, add them to the JSON
- Do NOT guess or hallucinate — only extract what is clearly visible"""

with st.spinner("🔍 AI reading your bill…"):
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

        # Prepare image for API
        if file_ext == "pdf":
            # For PDFs use document type
            b64 = base64.standard_b64encode(file_bytes).decode("utf-8")
            content = [
                {
                    "type": "document",
                    "source": {"type": "base64", "media_type": "application/pdf", "data": b64},
                },
                {"type": "text", "text": EXTRACT_PROMPT},
            ]
        else:
            media_map = {
                "jpg": "image/jpeg", "jpeg": "image/jpeg",
                "png": "image/png",  "webp": "image/webp",
            }
            media_type = media_map.get(file_ext, "image/jpeg")
            b64 = base64.standard_b64encode(file_bytes).decode("utf-8")
            content = [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": media_type, "data": b64},
                },
                {"type": "text", "text": EXTRACT_PROMPT},
            ]

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            messages=[{"role": "user", "content": content}],
        )
        raw_text  = response.content[0].text
        clean     = raw_text.replace("```json", "").replace("```", "").strip()
        bill_data = json.loads(clean)
        ai_worked = True

    except Exception as e:
        # Demo fallback
        bill_data = {
            "Consumer Name":     "Rajesh Patel",
            "Account No.":       "SU-4821-93",
            "Consumer No.":      "GJ-0482-19308",
            "Billing Period":    "01-02-2025 to 28-02-2025",
            "Bill Date":         "05-03-2025",
            "Due Date":          "15-03-2025",
            "Units Consumed":    "284 kWh",
            "Amount Due":        "₹2,340",
            "Sanctioned Load":   "5 kW",
            "Connected Load":    "3.8 kW",
            "Tariff Category":   "LT-2 Residential",
            "Fixed Charges":     "₹380",
            "Energy Charges":    "₹1,776",
            "Taxes & Duties":    "₹184",
            "DISCOM / Utility":  "DGVCL",
            "Meter No.":         "LT01082947",
            "Reading (Previous)":"14,210",
            "Reading (Current)": "14,494",
            "Power Factor":      "0.98",
            "Arrears":           "₹0",
        }
        ai_worked = False
        st.warning(
            f"⚠️ AI API not available (demo mode). Error: {str(e)[:80]}…\n\n"
            "Add `ANTHROPIC_API_KEY` in `.streamlit/secrets.toml` for real extraction."
        )

# ── Display extracted fields ─────────────────────────────────
st.markdown("---")
st.markdown("### 📋 Extracted Bill Details")

if ai_worked:
    st.markdown(
        '<div class="success-banner">✅ AI successfully extracted bill data</div>',
        unsafe_allow_html=True
    )

# Filter non-null fields
visible_fields = {k: v for k, v in bill_data.items() if v and v != "null" and v is not None}

# Grid display — 3 columns
field_items = list(visible_fields.items())
n_cols = 3
rows   = [field_items[i:i+n_cols] for i in range(0, len(field_items), n_cols)]

for row in rows:
    cols = st.columns(n_cols)
    for j, (key, val) in enumerate(row):
        with cols[j]:
            # Highlight important fields
            if any(kw in key.lower() for kw in ["amount", "due", "units", "charges"]):
                color = "#1D9E75"
            elif "date" in key.lower():
                color = "#60a5fa"
            else:
                color = "#fff"
            st.markdown(f"""
            <div class="bill-field">
              <div class="bill-label">{key}</div>
              <div class="bill-value" style="color:{color};">{val}</div>
            </div>""", unsafe_allow_html=True)
        st.write("")

# ── Download extracted data ──────────────────────────────────
if can("export_excel"):
    export_df = pd.DataFrame(
        list(visible_fields.items()), columns=["Field", "Value"]
    )
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Extracted Data (CSV)",
        data=csv_bytes,
        file_name=f"bill_{uploaded_file.name.split('.')[0]}.csv",
        mime="text/csv",
    )

# ── AI Savings Analysis ──────────────────────────────────────
st.markdown("### 🤖 AI Bill Analysis & Savings Tips")

units_str  = str(visible_fields.get("Units Consumed", ""))
units_num  = float(''.join(filter(lambda c: c.isdigit() or c == '.', units_str)) or monthly_kwh)
amount_str = str(visible_fields.get("Amount Due", ""))
amount_num = float(''.join(filter(lambda c: c.isdigit() or c == '.', amount_str)) or (units_num * rate))

with st.spinner("✦ AI analyzing your bill…"):
    insight_prompt = f"""You are an electricity bill analyst for India.
Bill details: {json.dumps(visible_fields, ensure_ascii=False)}

User's consumption from energy data: {monthly_kwh:.1f} kWh this month.
Electricity rate: ₹{rate}/kWh.

Give an analysis in exactly these 4 points (start each with •):
1. Usage assessment: Is {units_num:.0f} kWh high / normal / low for this home type? Compare to Indian average.
2. Bill breakdown: Which charge component is highest? Is anything unusual?
3. Savings tip: ONE specific actionable tip to reduce bill by the most ₹. Include estimate.
4. Solar potential: Based on this bill, what solar system size would eliminate most of this bill?

Keep each point to 2 sentences max. Use ₹ for amounts."""

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
        resp = client.messages.create(
            model="claude-sonnet-4-20250514", max_tokens=500,
            messages=[{"role": "user", "content": insight_prompt}]
        )
        ai_insight = resp.content[0].text
    except Exception:
        avg_indian = 120
        usage_level = "above average" if units_num > 200 else "average" if units_num > 100 else "below average"
        ai_insight = (
            f"• **Usage:** {units_num:.0f} kWh is {usage_level} for an Indian household "
            f"(national avg: {avg_indian} kWh/month for 1BHK, ~250 for 3BHK).\n\n"
            f"• **Bill breakdown:** Energy charges (₹{amount_num*0.76:.0f}) are the largest component at ~76%. "
            f"Fixed charges are unavoidable but energy charges can be reduced.\n\n"
            f"• **Top tip:** Shift AC, water heater, and washing machine to 2–6 AM off-peak hours. "
            f"This alone could save ₹{round(amount_num*0.15):.0f}–₹{round(amount_num*0.20):.0f}/month (~15–20% reduction).\n\n"
            f"• **Solar potential:** A 3–5 kW rooftop solar system would offset "
            f"{'most' if units_num < 400 else 'about half'} of your {units_num:.0f} kWh usage, "
            f"effectively reducing monthly bill to near-zero after ~4 years payback."
        )

st.markdown(
    f'<div class="ai-box">{ai_insight.replace(chr(10), "<br>")}</div>',
    unsafe_allow_html=True
)

# ── Compare with historical ──────────────────────────────────
if not filtered_df.empty:
    st.markdown("### 📊 Bill vs Your Energy Data")
    data_kwh = filtered_df["energy"].sum()
    col1, col2, col3 = st.columns(3)

    with col1:
        diff = units_num - data_kwh
        st.metric(
            "Bill Units", f"{units_num:.0f} kWh",
            delta=f"{diff:+.1f} kWh vs your data",
            delta_color="inverse"
        )
    with col2:
        bill_rate = amount_num / units_num if units_num > 0 else rate
        st.metric("Effective Rate", f"₹{bill_rate:.2f}/kWh",
                  delta=f"vs ₹{rate} base rate",
                  delta_color="off")
    with col3:
        potential = amount_num * 0.18
        st.metric("Potential Saving", f"₹{potential:.0f}/month",
                  delta="with AI optimization", delta_color="normal")

# Chatbot
total_energy = filtered_df["energy"].sum() if not filtered_df.empty else 0
cost         = total_energy * rate
peak_hour    = int(filtered_df.groupby("hour")["energy"].mean().idxmax()) if not filtered_df.empty else 18
anomalies    = filtered_df[filtered_df["energy"] > filtered_df["energy"].mean() + 2 * filtered_df["energy"].std()] if not filtered_df.empty else pd.DataFrame()
show_chatbot(total_energy, cost, peak_hour, anomalies, rate,
             selected_month_name, ROLE_LABELS.get(st.session_state.role, ""))
