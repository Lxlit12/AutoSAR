# AutoSAR/dashboard.py
import streamlit as st
import requests
import time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# ── Config ──────────────────────────────────────────────────────────────────
API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="AutoSAR Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Dark Theme CSS ───────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Base */
    .stApp { background-color: #0e1117; color: #e0e0e0; }
    section[data-testid="stSidebar"] { background-color: #161b22; border-right: 1px solid #30363d; }

    /* Cards */
    .card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 16px;
    }
    .card-metric {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 18px 20px;
        text-align: center;
    }
    .metric-value { font-size: 2rem; font-weight: 700; margin: 4px 0; }
    .metric-label { font-size: 0.8rem; color: #8b949e; text-transform: uppercase; letter-spacing: 1px; }

    /* Risk badges */
    .badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    .badge-critical { background: #3d1a1a; color: #ff4d4d; border: 1px solid #ff4d4d; }
    .badge-high     { background: #3d2a0e; color: #ff9500; border: 1px solid #ff9500; }
    .badge-medium   { background: #2a2a0e; color: #ffd700; border: 1px solid #ffd700; }
    .badge-low      { background: #0e2a1a; color: #00c853; border: 1px solid #00c853; }
    .badge-cleared  { background: #0e1a2a; color: #4fc3f7; border: 1px solid #4fc3f7; }

    /* SAR Report box */
    .sar-box {
        background: #0d1117;
        border: 1px solid #30363d;
        border-left: 4px solid #ff4d4d;
        border-radius: 8px;
        padding: 20px;
        font-family: 'Courier New', monospace;
        font-size: 0.85rem;
        line-height: 1.7;
        white-space: pre-wrap;
        color: #c9d1d9;
    }

    /* Inputs */
    .stNumberInput input, .stSelectbox select {
        background-color: #161b22 !important;
        border: 1px solid #30363d !important;
        color: #e0e0e0 !important;
        border-radius: 8px !important;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #238636, #2ea043);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 28px;
        font-weight: 600;
        font-size: 0.95rem;
        width: 100%;
        transition: opacity 0.2s;
    }
    .stButton > button:hover { opacity: 0.85; }

    /* Section headers */
    .section-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #58a6ff;
        margin-bottom: 16px;
        padding-bottom: 8px;
        border-bottom: 1px solid #30363d;
    }

    /* Hide Streamlit branding */
    #MainMenu, footer, header { visibility: hidden; }

    /* Divider */
    hr { border-color: #30363d; }
</style>
""", unsafe_allow_html=True)

# ── Session State ────────────────────────────────────────────────────────────
if "reports" not in st.session_state:
    st.session_state.reports = []  # list of dicts

# ── Helpers ──────────────────────────────────────────────────────────────────
def get_risk_level(prob):
    if prob >= 0.90: return "CRITICAL"
    if prob >= 0.85: return "HIGH"
    if prob >= 0.70: return "MEDIUM"
    return "LOW"

def risk_badge(level):
    cls = {"CRITICAL": "badge-critical", "HIGH": "badge-high",
           "MEDIUM": "badge-medium", "LOW": "badge-low", "CLEARED": "badge-cleared"}
    return f'<span class="badge {cls.get(level, "badge-low")}">{level}</span>'

def poll_report(case_id, timeout=60):
    start = time.time()
    while time.time() - start < timeout:
        r = requests.get(f"{API_URL}/report_status/{case_id}")
        data = r.json()
        if data.get("status") in ("COMPLETED", "FAILED"):
            return data
        time.sleep(2)
    return {"status": "TIMEOUT"}

TYPE_MAP = {
    "PAYMENT (1)": 1,
    "TRANSFER (2)": 2,
    "CASH_OUT (3)": 3,
    "DEBIT (4)": 4,
    "CASH_IN (5)": 5
}

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🛡️ AutoSAR")
    st.markdown("<p style='color:#8b949e;font-size:0.8rem;'>AML Suspicious Activity Report Generator</p>", unsafe_allow_html=True)
    st.markdown("---")
    page = st.radio("Navigate", ["🔍 Analyze Transaction", "📊 Risk Analytics"], label_visibility="collapsed")
    st.markdown("---")

    # API health
    try:
        health = requests.get(f"{API_URL}/health", timeout=2).json()
        st.markdown("🟢 **API Status:** Online")
    except:
        st.markdown("🔴 **API Status:** Offline")
        st.caption("Start with: `uvicorn app.main:app --reload`")

    st.markdown(f"<p style='color:#8b949e;font-size:0.75rem;margin-top:16px;'>Session reports: {len(st.session_state.reports)}</p>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Analyze Transaction
# ════════════════════════════════════════════════════════════════════════════
if page == "🔍 Analyze Transaction":

    st.markdown("# 🔍 Transaction Analysis")
    st.markdown("<p style='color:#8b949e;'>Submit a financial transaction for AML fraud screening and SAR generation.</p>", unsafe_allow_html=True)
    st.markdown("---")

    with st.form("tx_form"):
        st.markdown('<div class="section-title">Transaction Details</div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            step        = st.number_input("Step (time unit)", min_value=1, value=1)
            tx_type_str = st.selectbox("Transaction Type", list(TYPE_MAP.keys()))
            amount      = st.number_input("Amount (₹)", min_value=0.0, value=181.0, format="%.2f")

        with col2:
            oldbalanceOrg  = st.number_input("Sender Balance Before (₹)", min_value=0.0, value=181.0, format="%.2f")
            newbalanceOrig = st.number_input("Sender Balance After (₹)",  min_value=0.0, value=0.0,   format="%.2f")
            oldbalanceDest = st.number_input("Dest Balance Before (₹)",   min_value=0.0, value=0.0,   format="%.2f")
            newbalanceDest = st.number_input("Dest Balance After (₹)",    min_value=0.0, value=0.0,   format="%.2f")

        submitted = st.form_submit_button("🚀 Analyze Transaction")

    if submitted:
        payload = {
            "step": step,
            "type": TYPE_MAP[tx_type_str],
            "amount": amount,
            "oldbalanceOrg": oldbalanceOrg,
            "newbalanceOrig": newbalanceOrig,
            "oldbalanceDest": oldbalanceDest,
            "newbalanceDest": newbalanceDest
        }

        with st.spinner("Submitting transaction..."):
            try:
                res = requests.post(f"{API_URL}/analyze_transaction", json=payload).json()
            except Exception as e:
                st.error(f"API Error: {e}")
                st.stop()

        fraud_prob = res.get("fraud_probability", 0)
        status     = res.get("status", "UNKNOWN")
        risk_level = get_risk_level(fraud_prob) if status == "FLAGGED" else "CLEARED"

        # ── Metrics row ──
        st.markdown("### Results")
        m1, m2, m3 = st.columns(3)
        with m1:
            color = "#ff4d4d" if fraud_prob > 0.85 else "#00c853"
            st.markdown(f"""
            <div class="card-metric">
                <div class="metric-label">Fraud Probability</div>
                <div class="metric-value" style="color:{color}">{fraud_prob:.4f}</div>
            </div>""", unsafe_allow_html=True)
        with m2:
            st.markdown(f"""
            <div class="card-metric">
                <div class="metric-label">Status</div>
                <div class="metric-value" style="font-size:1.4rem;">{risk_badge(risk_level)}</div>
            </div>""", unsafe_allow_html=True)
        with m3:
            st.markdown(f"""
            <div class="card-metric">
                <div class="metric-label">Amount</div>
                <div class="metric-value" style="color:#58a6ff;">₹{amount:,.2f}</div>
            </div>""", unsafe_allow_html=True)

        # ── SAR Generation ──
        if status == "FLAGGED":
            case_id = res.get("case_id")
            st.markdown(f"<p style='color:#8b949e;margin-top:12px;'>Case ID: <code>{case_id}</code></p>", unsafe_allow_html=True)

            with st.spinner("⏳ Generating SAR report... (this may take 15–30 seconds)"):
                report = poll_report(case_id)

            if report.get("status") == "COMPLETED":
                sar_text = report.get("sar_report", "")

                st.success("✅ SAR Report Generated")
                st.markdown("### 📄 Suspicious Activity Report")
                st.markdown(f'<div class="sar-box">{sar_text}</div>', unsafe_allow_html=True)

                # Save to session
                st.session_state.reports.append({
                    "case_id": case_id,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "type": tx_type_str,
                    "amount": amount,
                    "fraud_prob": fraud_prob,
                    "risk_level": risk_level,
                    "sar": sar_text
                })

                # Download button
                st.download_button(
                    label="⬇️ Download SAR Report",
                    data=sar_text,
                    file_name=f"SAR_{case_id[:8]}.txt",
                    mime="text/plain"
                )

            elif report.get("status") == "FAILED":
                st.error(f"SAR generation failed: {report.get('error')}")
            else:
                st.warning("Report timed out. Poll manually at `/report_status/{case_id}`")

        else:
            st.success("✅ Transaction cleared — no suspicious activity detected.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Risk Analytics
# ════════════════════════════════════════════════════════════════════════════
elif page == "📊 Risk Analytics":

    st.markdown("# 📊 Risk Analytics")
    st.markdown("<p style='color:#8b949e;'>Statistics and charts from this session's analyzed transactions.</p>", unsafe_allow_html=True)
    st.markdown("---")

    reports = st.session_state.reports

    if not reports:
        st.info("No transactions analyzed yet. Go to **Analyze Transaction** and submit some.")
        st.stop()

    df = pd.DataFrame(reports)

    # ── Summary metrics ──
    total    = len(df)
    flagged  = len(df[df["risk_level"] != "CLEARED"])
    critical = len(df[df["risk_level"] == "CRITICAL"])
    avg_prob = df["fraud_prob"].mean()

    c1, c2, c3, c4 = st.columns(4)
    metrics = [
        ("Total Analyzed", str(total), "#58a6ff"),
        ("Flagged", str(flagged), "#ff9500"),
        ("Critical", str(critical), "#ff4d4d"),
        ("Avg Fraud Prob", f"{avg_prob:.4f}", "#e0e0e0"),
    ]
    for col, (label, val, color) in zip([c1, c2, c3, c4], metrics):
        with col:
            col.markdown(f"""
            <div class="card-metric">
                <div class="metric-label">{label}</div>
                <div class="metric-value" style="color:{color}">{val}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    col_l, col_r = st.columns(2)

    # ── Risk Level Donut ──
    with col_l:
        st.markdown("#### Risk Level Distribution")
        risk_counts = df["risk_level"].value_counts().reset_index()
        risk_counts.columns = ["Risk Level", "Count"]

        color_map = {
            "CRITICAL": "#ff4d4d", "HIGH": "#ff9500",
            "MEDIUM": "#ffd700",   "LOW": "#00c853", "CLEARED": "#4fc3f7"
        }
        colors = [color_map.get(r, "#8b949e") for r in risk_counts["Risk Level"]]

        fig_donut = go.Figure(go.Pie(
            labels=risk_counts["Risk Level"],
            values=risk_counts["Count"],
            hole=0.55,
            marker=dict(colors=colors, line=dict(color="#0e1117", width=2)),
            textinfo="label+percent",
            textfont=dict(color="#e0e0e0", size=13)
        ))
        fig_donut.update_layout(
            paper_bgcolor="#161b22", plot_bgcolor="#161b22",
            font=dict(color="#e0e0e0"),
            showlegend=False, margin=dict(t=20, b=20, l=20, r=20),
            height=300
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    # ── Fraud Probability Bar ──
    with col_r:
        st.markdown("#### Fraud Probability per Transaction")
        bar_colors = [color_map.get(r, "#8b949e") for r in df["risk_level"]]

        fig_bar = go.Figure(go.Bar(
            x=[f"#{i+1}" for i in range(len(df))],
            y=df["fraud_prob"],
            marker=dict(color=bar_colors, line=dict(color="#0e1117", width=1)),
            text=[f"{p:.3f}" for p in df["fraud_prob"]],
            textposition="outside",
            textfont=dict(color="#e0e0e0", size=11)
        ))
        fig_bar.add_hline(y=0.85, line_dash="dash", line_color="#ff4d4d",
                          annotation_text="Threshold (0.85)", annotation_font_color="#ff4d4d")
        fig_bar.update_layout(
            paper_bgcolor="#161b22", plot_bgcolor="#161b22",
            font=dict(color="#e0e0e0"),
            xaxis=dict(gridcolor="#30363d", title="Transaction"),
            yaxis=dict(gridcolor="#30363d", title="Fraud Probability", range=[0, 1.1]),
            margin=dict(t=30, b=20, l=20, r=20),
            height=300
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Transaction Type Breakdown ──
    st.markdown("#### Transaction Type Breakdown")
    type_counts = df["type"].value_counts().reset_index()
    type_counts.columns = ["Type", "Count"]

    fig_type = px.bar(
        type_counts, x="Type", y="Count",
        color="Count",
        color_continuous_scale=[[0, "#1f3a5f"], [1, "#58a6ff"]],
        text="Count"
    )
    fig_type.update_layout(
        paper_bgcolor="#161b22", plot_bgcolor="#161b22",
        font=dict(color="#e0e0e0"),
        xaxis=dict(gridcolor="#30363d"),
        yaxis=dict(gridcolor="#30363d"),
        coloraxis_showscale=False,
        margin=dict(t=20, b=20, l=20, r=20),
        height=280
    )
    fig_type.update_traces(textposition="outside", textfont=dict(color="#e0e0e0"))
    st.plotly_chart(fig_type, use_container_width=True)

    # ── Session Table ──
    st.markdown("#### Session Report Log")
    display_df = df[["timestamp", "type", "amount", "fraud_prob", "risk_level", "case_id"]].copy()
    display_df.columns = ["Time", "Type", "Amount (₹)", "Fraud Prob", "Risk Level", "Case ID"]
    display_df["Amount (₹)"] = display_df["Amount (₹)"].apply(lambda x: f"₹{x:,.2f}")
    display_df["Fraud Prob"] = display_df["Fraud Prob"].apply(lambda x: f"{x:.4f}")
    st.dataframe(display_df, use_container_width=True, hide_index=True)