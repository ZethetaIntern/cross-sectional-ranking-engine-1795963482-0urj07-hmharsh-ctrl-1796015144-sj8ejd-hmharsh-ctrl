"""Streamlit dashboard for the stock-ranking engine.  Run from the project root:  streamlit run dashboard.py"""
from pathlib import Path
from urllib.parse import quote
import pandas as pd
import plotly.express as px
import streamlit as st

OUT = Path("outputs")
st.set_page_config(page_title="Stock-Ranking Engine", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

# animated background art: a price-chart line with faint bars (decorative only)
art = quote("""<svg xmlns='http://www.w3.org/2000/svg' width='600' height='300' fill='none' stroke='#b6a8ff'>
<path opacity='.22' stroke-width='2' d='M0 220L60 190L110 205L170 140L230 165L300 100L360 130L420 80L480 150L540 170L600 220'/>
<path opacity='.10' stroke-width='14' d='M30 300V250M90 300V230M150 300V260M210 300V215M270 300V240M330 300V200M390 300V255M450 300V225M510 300V245M570 300V235'/></svg>""")

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Outfit:wght@500;700&display=swap');
.stApp{{font-family:'DM Sans',sans-serif;background:#11121d}}
.stApp::before{{content:"";position:fixed;inset:0;pointer-events:none;
 background:radial-gradient(circle at 15% 10%,#8978d955,transparent 35%),radial-gradient(circle at 90% 40%,#2dd4bf30,transparent 35%);
 animation:glow 12s ease-in-out infinite alternate}}
.stApp::after{{content:"";position:fixed;left:0;right:0;bottom:0;height:300px;pointer-events:none;
 background:url("data:image/svg+xml,{art}") repeat-x;animation:ticker 30s linear infinite}}
[data-testid="stHeader"]{{background:transparent}}
[data-testid="stSidebar"]{{background:#191a29ee}}
h1,h3{{font-family:'Outfit',sans-serif!important}}
.box{{background:#232231d9;border:1px solid #968cbe33;border-radius:17px;padding:18px;margin-bottom:14px;
 animation:appear .6s ease both;transition:transform .25s,border-color .25s}}
.box:hover{{transform:translateY(-4px);border-color:#b6a8ff}}
.block-container{{padding-top:2rem;padding-bottom:1rem}}
.box small{{color:#a8a4b8}}.box b{{display:block;font:700 29px 'Outfit',sans-serif;color:#b6a8ff}}
@keyframes glow{{to{{opacity:.45;transform:scale(1.15)}}}}
@keyframes ticker{{to{{background-position-x:600px}}}}
@keyframes appear{{from{{opacity:0;transform:translateY(12px)}}}}
@media(prefers-reduced-motion:reduce){{.stApp::before,.stApp::after,.box{{animation:none}}}}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_csv(path)


def get(name):
    p = OUT / name
    if not p.exists():
        st.info(f"{p} not found. Run the script that creates it, then refresh.")
        return None
    return load(str(p), p.stat().st_mtime)


def show(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=10, r=10, t=30, b=10), legend_title_text="", height=420)
    st.plotly_chart(fig, theme=None)


def box(col, label, value, note):
    col.markdown(f'<div class="box"><small>{label}</small><b>{value}</b><small>{note}</small></div>', unsafe_allow_html=True)


st.sidebar.title("◈ Control panel")
page = st.sidebar.radio("View", ["Overview", "Models", "IC decay", "Coverage", "All results"])
st.sidebar.divider()
st.sidebar.caption("Nifty 500, 21-day horizon. Test period Feb 2022 to Oct 2026.")

st.title("Stock-Ranking Engine")
st.caption("Cross-sectional ranking of Indian equities")

if page == "Overview":
    kpis = [("Ensemble rank IC", "0.0356", "IC-IR 0.451"), ("Non-overlap t-stat", "2.77", "The trustworthy t-stat"),
            ("Calibration ECE", "0.006", "Rolling Platt, out of time"), ("Conformal coverage", "0.799", "Target 0.80"),
            ("Top-30 net IR at 25 bps", "0.40", "t = 0.84, not significant"), ("Python vs R checks", "50 / 50", "All comparisons pass")]
    for row in (kpis[:3], kpis[3:]):
        for col, k in zip(st.columns(3), row):
            box(col, *k)

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Model comparison")
        d = get("day11_ensemble_lift.csv")
        if d is not None:
            show(px.bar(d.sort_values("mean_ic"), x="mean_ic", y="model", orientation="h",
                        color="mean_ic", color_continuous_scale="Purp"))
    with right:
        st.subheader("IC decay")
        d = get("day7_ic_decay.csv")
        if d is not None:
            show(px.line(d, x="horizon_days", y="mean_ic", color="signal", markers=True))

    left, right = st.columns([2, 1], gap="large")
    with left:
        st.subheader("Coverage by month")
        d = get("day8_coverage_by_month.csv")
        if d is not None:
            fig = px.line(d, x=d.columns[0], y=list(d.columns[1:]))
            fig.add_hline(y=0.8, line_dash="dash", annotation_text="Target 0.80")
            show(fig)
    with right:
        st.subheader("Read with care")
        box(right, "Costs", "Sensitive", "Net IR is about zero at 50 bps.")
        box(right, "Universe", "Biased", "Today's Nifty 500, so survivorship bias applies.")
        box(right, "Transfer coefficient", "About 0.5", "Skill sits mostly in smaller, less liquid names.")

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("How the engine works")
        st.dataframe(pd.DataFrame([
            ("Data", "Nifty 500 prices and volume"), ("Features", "11 point-in-time signals"),
            ("Label", "Beats the median over 21 days"), ("Ranking", "Learning-to-rank and ensemble"),
            ("Calibration", "Rolling Platt probabilities"), ("Uncertainty", "Conformal selection"),
            ("Governance", "Audit chain, lineage, PII scan, model card")], columns=["Stage", "What happens"]),
            hide_index=True, width="stretch")
    with right:
        st.subheader("What the metrics mean")
        st.dataframe(pd.DataFrame([
            ("Rank IC", "How well the ranking matches later returns"), ("IC-IR", "IC mean divided by its variation"),
            ("t-stat", "Strength of evidence on separate windows"), ("ECE", "Gap between predicted and actual odds"),
            ("Coverage", "How often the true outcome is in the set"), ("Net IR", "Risk-adjusted return after costs")],
            columns=["Metric", "Meaning"]), hide_index=True, width="stretch")

elif page == "Models":
    d = get("day11_ensemble_lift.csv")
    if d is not None:
        metric = st.sidebar.selectbox("Metric", list(d.select_dtypes("number").columns))
        ranked = d.dropna(subset=[metric]).sort_values(metric, ascending=False)
        for col, (_, r) in zip(st.columns(3), ranked.head(3).iterrows()):
            box(col, r["model"], f"{r[metric]:.4f}", f"Highest values of {metric}")
        show(px.bar(ranked[::-1], x=metric, y="model", orientation="h", color=metric, color_continuous_scale="Purp"))
        st.dataframe(d, hide_index=True)

elif page == "IC decay":
    d = get("day7_ic_decay.csv")
    if d is not None:
        options = list(d["signal"].unique())
        picked = st.sidebar.multiselect("Signals", options, default=options)
        show(px.line(d[d["signal"].isin(picked)], x="horizon_days", y="mean_ic", color="signal", markers=True))

elif page == "Coverage":
    d = get("day8_coverage_by_month.csv")
    if d is not None:
        options = list(d.columns[1:])
        picked = st.sidebar.multiselect("Schemes", options, default=options)
        if picked:
            fig = px.line(d, x=d.columns[0], y=picked)
            fig.add_hline(y=0.8, line_dash="dash", annotation_text="Target 0.80")
            fig.update_xaxes(rangeslider_visible=True)
            show(fig)

else:
    names = sorted(p.name for p in OUT.glob("*.csv"))
    if names:
        name = st.sidebar.selectbox("Result file", names)
        d = get(name)
        query = st.sidebar.text_input("Filter rows containing")
        if query:
            d = d[d.astype(str).apply(lambda c: c.str.contains(query, case=False, regex=False)).any(axis=1)]
        st.dataframe(d, hide_index=True)
        st.download_button("Download shown rows", d.to_csv(index=False), name, "text/csv")
    else:
        st.info("No CSV files in outputs/. Start this app from the project root.")

st.divider()
st.caption("Survivorship-biased universe; price and volume features only. Research project, not investment advice.")