"""Generate publication-grade EDA charts and a self-contained interactive HTML Risk Dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = PROJECT_ROOT / "data" / "processed" / "loans_cleaned.csv"
FIG_DIR = PROJECT_ROOT / "reports" / "figures"
DASHBOARD_HTML = PROJECT_ROOT / "dashboard" / "loan_risk_dashboard.html"

INCOME_ORDER = [
    "Low (<$40K)",
    "Lower-Middle ($40K-$65K)",
    "Upper-Middle ($65K-$100K)",
    "High ($100K-$150K)",
    "Affluent ($150K+)",
]
GRADE_ORDER = ["A", "B", "C", "D", "E", "F", "G"]
RB_ORDER = ["RB1 - Low Risk", "RB2 - Moderate Risk", "RB3 - High Risk", "RB4 - Critical Risk"]

sns.set_theme(style="whitegrid", context="notebook")


def generate_charts(df: pd.DataFrame) -> None:
    """Create 5 high-DPI analytical charts in `reports/figures/`."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Default Rate & Loan Count by Grade
    g_stats = (
        df.groupby("grade")
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"), default_rate=("is_default", "mean"))
        .reindex(GRADE_ORDER)
    )
    g_stats["default_rate_pct"] = g_stats["default_rate"] * 100.0

    fig, ax1 = plt.subplots(figsize=(10, 5.5))
    bars = ax1.bar(g_stats.index, g_stats["loans"], color="#CBD5E1", edgecolor="#64748B", label="Loan Count")
    ax1.set_xlabel("Credit Grade", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Number of Loans", fontsize=11, color="#334155")
    ax1.set_title("Loan Volume & Default Rate by Credit Grade (A–G)", fontsize=13, fontweight="bold", pad=12)

    ax2 = ax1.twinx()
    ax2.plot(g_stats.index, g_stats["default_rate_pct"], color="#DC2626", marker="o", linewidth=2.5, markersize=8, label="Default Rate %")
    ax2.set_ylabel("Default Rate (%)", fontsize=11, color="#DC2626")
    ax2.grid(False)

    for idx, (x, val) in enumerate(zip(g_stats.index, g_stats["default_rate_pct"])):
        ax2.annotate(f"{val:.2f}%", (x, val), textcoords="offset points", xytext=(0, 8), ha="center", fontweight="bold", color="#991B1B")
    for bar in bars:
        h = bar.get_height()
        ax1.annotate(f"{int(h):,}", (bar.get_x() + bar.get_width() / 2, h), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=8.5, color="#475569")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_default_rate_by_grade.png", dpi=180)
    plt.close(fig)

    # 2. Risk Band Performance & Concentration
    rb_stats = (
        df.groupby("risk_band_label")
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"), default_rate=("is_default", "mean"), ead=("exposure_at_default", "sum"))
        .reindex(RB_ORDER)
    )
    rb_stats["default_rate_pct"] = rb_stats["default_rate"] * 100.0
    rb_stats["loan_share_pct"] = rb_stats["loans"] / len(df) * 100.0
    rb_stats["default_share_pct"] = rb_stats["defaults"] / rb_stats["defaults"].sum() * 100.0

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))
    palette = ["#16A34A", "#EAB308", "#F97316", "#DC2626"]
    b1 = axes[0].bar(rb_stats.index, rb_stats["default_rate_pct"], color=palette)
    axes[0].set_title("Default Rate (%) by Risk Band", fontsize=12, fontweight="bold")
    axes[0].set_ylabel("Default Rate (%)")
    axes[0].tick_params(axis="x", rotation=18)
    for b in b1:
        axes[0].annotate(f"{b.get_height():.2f}%", (b.get_x() + b.get_width() / 2, b.get_height()), textcoords="offset points", xytext=(0, 4), ha="center", fontweight="bold")

    x = np.arange(len(rb_stats))
    w = 0.36
    axes[1].bar(x - w / 2, rb_stats["loan_share_pct"], width=w, color="#3B82F6", label="Share of Loans (%)")
    axes[1].bar(x + w / 2, rb_stats["default_share_pct"], width=w, color="#EF4444", label="Share of Defaults (%)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(rb_stats.index, rotation=18)
    axes[1].set_title("Risk Concentration: Loan Share vs. Default Share", fontsize=12, fontweight="bold")
    axes[1].set_ylabel("Portfolio Share (%)")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_risk_band_performance.png", dpi=180)
    plt.close(fig)

    # 3. Default Rate by Income Band and Loan Purpose
    inc_stats = (
        df.groupby("income_band")
        .agg(loans=("loan_id", "count"), default_rate=("is_default", "mean"))
        .reindex(INCOME_ORDER)
    )
    inc_stats["default_rate_pct"] = inc_stats["default_rate"] * 100.0

    purp_stats = (
        df.groupby("loan_purpose_clean")
        .agg(loans=("loan_id", "count"), default_rate=("is_default", "mean"))
        .sort_values("default_rate", ascending=True)
    )
    purp_stats["default_rate_pct"] = purp_stats["default_rate"] * 100.0

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.5))
    b_inc = axes[0].barh(inc_stats.index, inc_stats["default_rate_pct"], color="#0EA5E9")
    axes[0].set_title("Default Rate (%) by Borrower Income Band", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Default Rate (%)")
    for b in b_inc:
        axes[0].annotate(f"{b.get_width():.2f}%", (b.get_width(), b.get_y() + b.get_height() / 2), textcoords="offset points", xytext=(4, 0), va="center", fontsize=9)

    b_purp = axes[1].barh(purp_stats.index, purp_stats["default_rate_pct"], color="#8B5CF6")
    axes[1].set_title("Default Rate (%) by Loan Purpose", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Default Rate (%)")
    for b in b_purp:
        axes[1].annotate(f"{b.get_width():.2f}%", (b.get_width(), b.get_y() + b.get_height() / 2), textcoords="offset points", xytext=(4, 0), va="center", fontsize=9)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_default_by_income_and_purpose.png", dpi=180)
    plt.close(fig)

    # 4. Heatmap: Grade x Income Band Default Rate (%)
    pivot = (
        df.pivot_table(index="grade", columns="income_band", values="is_default", aggfunc="mean")
        .reindex(index=GRADE_ORDER, columns=INCOME_ORDER)
        * 100.0
    )
    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    sns.heatmap(pivot, annot=True, fmt=".2f", cmap="YlOrRd", linewidths=0.5, cbar_kws={"label": "Default Rate (%)"}, ax=ax)
    ax.set_title("Default Rate (%) Matrix: Credit Grade × Income Band", fontsize=13, fontweight="bold", pad=10)
    ax.set_xlabel("Income Band")
    ax.set_ylabel("Credit Grade")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "04_grade_income_heatmap.png", dpi=180)
    plt.close(fig)

    # 5. DTI & LTI Distribution by Default Status
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    df_plot = df.copy()
    df_plot["Status"] = np.where(df_plot["is_default"] == 1, "Defaulted", "Non-Default")
    sns.boxplot(data=df_plot, x="Status", y="effective_dti_capped", hue="Status", palette={"Non-Default": "#38BDF8", "Defaulted": "#EF4444"}, legend=False, ax=axes[0])
    axes[0].set_title("Effective DTI (%) by Default Status", fontsize=12, fontweight="bold")
    axes[0].set_ylabel("Effective DTI (Capped at 100%)")

    sns.boxplot(data=df_plot, x="Status", y="loan_to_income_ratio", hue="Status", palette={"Non-Default": "#38BDF8", "Defaulted": "#EF4444"}, legend=False, ax=axes[1])
    axes[1].set_title("Loan-to-Income Ratio by Default Status", fontsize=12, fontweight="bold")
    axes[1].set_ylabel("Loan-to-Income Ratio")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "05_dti_lti_risk_distribution.png", dpi=180)
    plt.close(fig)


def generate_interactive_html_dashboard(df: pd.DataFrame) -> None:
    """Build a self-contained interactive HTML dashboard with slicers and 3 drill-downs."""
    DASHBOARD_HTML.parent.mkdir(parents=True, exist_ok=True)

    compact_cols = [
        "loan_id",
        "grade",
        "sub_grade",
        "term",
        "loan_purpose_clean",
        "income_band",
        "homeownership",
        "verified_income",
        "state",
        "issue_month",
        "risk_band_label",
        "loan_status_clean",
        "loan_amount_clean",
        "interest_rate",
        "effective_dti",
        "risk_score",
        "exposure_at_default",
        "is_default",
        "is_strict_default",
    ]
    records = df[compact_cols].rename(
        columns={
            "loan_id": "id",
            "grade": "g",
            "sub_grade": "sg",
            "term": "t",
            "loan_purpose_clean": "p",
            "income_band": "ib",
            "homeownership": "h",
            "verified_income": "v",
            "state": "st",
            "issue_month": "m",
            "risk_band_label": "rb",
            "loan_status_clean": "ls",
            "loan_amount_clean": "amt",
            "interest_rate": "ir",
            "effective_dti": "dti",
            "risk_score": "rs",
            "exposure_at_default": "ead",
            "is_default": "def",
            "is_strict_default": "sdef",
        }
    ).to_dict(orient="records")

    data_json = json.dumps(records, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Loan Default Analysis &amp; Risk Dashboard</title>
<style>
  :root {{
    --bg: #0f172a;
    --card: #1e293b;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --danger: #ef4444;
    --warn: #f59e0b;
    --ok: #22c55e;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 20px;
  }}
  header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 18px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 12px;
  }}
  h1 {{ margin: 0; font-size: 1.5rem; }}
  .subtitle {{ color: var(--muted); font-size: 0.9rem; margin-top: 4px; }}
  .slicers {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 10px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 18px;
  }}
  .slicer label {{
    display: block;
    font-size: 0.75rem;
    color: var(--muted);
    margin-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .slicer select, .btn {{
    width: 100%;
    background: #0f172a;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 7px 9px;
    font-size: 0.85rem;
  }}
  .btn {{
    cursor: pointer;
    background: #0284c7;
    border-color: #0284c7;
    font-weight: 600;
    margin-top: 18px;
  }}
  .btn:hover {{ background: #0369a1; }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px;
  }}
  .kpi .label {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; }}
  .kpi .value {{ font-size: 1.45rem; font-weight: 700; margin-top: 6px; }}
  .kpi .sub {{ font-size: 0.78rem; color: var(--accent); margin-top: 4px; }}
  .grid-2 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(430px, 1fr));
    gap: 16px;
    margin-bottom: 16px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
  }}
  .panel-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
  }}
  .panel-title {{ font-size: 1rem; font-weight: 600; }}
  .drill-pill {{
    font-size: 0.75rem;
    color: var(--accent);
    cursor: pointer;
    background: rgba(56,189,248,0.12);
    border: 1px solid rgba(56,189,248,0.35);
    border-radius: 999px;
    padding: 3px 10px;
  }}
  .bar-row {{
    display: grid;
    grid-template-columns: 165px 1fr 125px;
    align-items: center;
    gap: 10px;
    margin: 7px 0;
    cursor: pointer;
    padding: 3px 4px;
    border-radius: 6px;
  }}
  .bar-row:hover {{ background: rgba(255,255,255,0.05); }}
  .bar-label {{ font-size: 0.83rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .bar-track {{ background: #0f172a; border-radius: 6px; height: 18px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 6px; transition: width 0.25s ease; }}
  .bar-stat {{ font-size: 0.8rem; text-align: right; color: var(--muted); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
  th, td {{ text-align: left; padding: 8px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-weight: 600; }}
  .badge {{
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
  }}
  .badge-def {{ background: rgba(239,68,68,0.2); color: #fca5a5; }}
  .badge-ok {{ background: rgba(34,197,94,0.2); color: #86efac; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Loan Default Analysis &amp; Credit Risk Dashboard</h1>
    <div class="subtitle">Public Lending Club Vintage (10,000 Loans) &bull; Interactive Slicers &amp; 3 Multi-Level Drill-Downs</div>
  </div>
  <div class="subtitle" id="activeSummary">Showing 10,000 loans</div>
</header>

<section class="slicers">
  <div class="slicer">
    <label for="fGrade">Credit Grade</label>
    <select id="fGrade"><option value="ALL">All Grades</option></select>
  </div>
  <div class="slicer">
    <label for="fIncome">Income Band</label>
    <select id="fIncome"><option value="ALL">All Income Bands</option></select>
  </div>
  <div class="slicer">
    <label for="fPurpose">Loan Purpose</label>
    <select id="fPurpose"><option value="ALL">All Purposes</option></select>
  </div>
  <div class="slicer">
    <label for="fRisk">Risk Band</label>
    <select id="fRisk"><option value="ALL">All Risk Bands</option></select>
  </div>
  <div class="slicer">
    <label for="fTerm">Loan Term</label>
    <select id="fTerm"><option value="ALL">All Terms</option></select>
  </div>
  <div class="slicer">
    <button class="btn" id="resetBtn">Reset All Slicers</button>
  </div>
</section>

<section class="kpis" id="kpiRow"></section>

<section class="grid-2">
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title" id="d1Title">Drill-Down 1: Grade &rarr; Sub-Grade &rarr; Purpose</span>
      <span class="drill-pill" id="d1Back">Level 1 (Click bar to drill)</span>
    </div>
    <div id="d1Chart"></div>
  </div>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title" id="d2Title">Drill-Down 2: Risk Band &rarr; Income Band &rarr; Homeownership</span>
      <span class="drill-pill" id="d2Back">Level 1 (Click bar to drill)</span>
    </div>
    <div id="d2Chart"></div>
  </div>
</section>

<section class="grid-2">
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title" id="d3Title">Drill-Down 3: Issue Month &rarr; Top States &rarr; Loan Status</span>
      <span class="drill-pill" id="d3Back">Level 1 (Click bar to drill)</span>
    </div>
    <div id="d3Chart"></div>
  </div>
  <div class="panel">
    <div class="panel-header">
      <span class="panel-title">High-Risk &amp; Defaulted Loan Drill-Through (Top 10 by Risk Score)</span>
    </div>
    <table>
      <thead>
        <tr>
          <th>Loan ID</th><th>Grade</th><th>Purpose</th><th>Income Band</th><th>Loan Amt</th><th>Risk Score</th><th>Status</th>
        </tr>
      </thead>
      <tbody id="detailBody"></tbody>
    </table>
  </div>
</section>

<script>
const LOANS = {data_json};

const state = {{
  d1: [], // path for drill 1: [grade, sub_grade]
  d2: [], // path for drill 2: [risk_band, income_band]
  d3: []  // path for drill 3: [issue_month, state]
}};

function uniq(arr) {{ return [...new Set(arr)]; }}

function initSlicers() {{
  const fill = (id, vals) => {{
    const el = document.getElementById(id);
    vals.forEach(v => {{
      const opt = document.createElement("option");
      opt.value = v; opt.textContent = v;
      el.appendChild(opt);
    }});
    el.addEventListener("change", render);
  }};
  fill("fGrade", ["A","B","C","D","E","F","G"]);
  fill("fIncome", ["Low (<$40K)","Lower-Middle ($40K-$65K)","Upper-Middle ($65K-$100K)","High ($100K-$150K)","Affluent ($150K+)"]);
  fill("fPurpose", uniq(LOANS.map(r => r.p)).sort());
  fill("fRisk", ["RB1 - Low Risk","RB2 - Moderate Risk","RB3 - High Risk","RB4 - Critical Risk"]);
  fill("fTerm", ["36","60"]);

  document.getElementById("resetBtn").addEventListener("click", () => {{
    ["fGrade","fIncome","fPurpose","fRisk","fTerm"].forEach(id => document.getElementById(id).value = "ALL");
    state.d1 = []; state.d2 = []; state.d3 = [];
    render();
  }});
  document.getElementById("d1Back").addEventListener("click", () => {{ state.d1.pop(); render(); }});
  document.getElementById("d2Back").addEventListener("click", () => {{ state.d2.pop(); render(); }});
  document.getElementById("d3Back").addEventListener("click", () => {{ state.d3.pop(); render(); }});
}}

function filteredLoans() {{
  const g = document.getElementById("fGrade").value;
  const ib = document.getElementById("fIncome").value;
  const p = document.getElementById("fPurpose").value;
  const rb = document.getElementById("fRisk").value;
  const t = document.getElementById("fTerm").value;
  return LOANS.filter(r =>
    (g === "ALL" || r.g === g) &&
    (ib === "ALL" || r.ib === ib) &&
    (p === "ALL" || r.p === p) &&
    (rb === "ALL" || r.rb === rb) &&
    (t === "ALL" || String(r.t) === t)
  );
}}

function fmtUSD(v) {{
  return "$" + Math.round(v).toLocaleString("en-US");
}}

function groupStats(rows, keyFn) {{
  const map = new Map();
  for (const r of rows) {{
    const k = keyFn(r);
    let obj = map.get(k);
    if (!obj) {{ obj = {{ key: k, n: 0, def: 0, amt: 0, ead: 0 }}; map.set(k, obj); }}
    obj.n++; obj.def += r.def; obj.amt += r.amt; obj.ead += r.ead;
  }}
  return [...map.values()].map(o => ({{ ...o, rate: o.n ? (o.def / o.n * 100) : 0 }}));
}}

function renderBars(containerId, items, canDrill, onClickItem, sortByRate=true) {{
  const el = document.getElementById(containerId);
  el.innerHTML = "";
  const sorted = sortByRate ? [...items].sort((a,b) => b.rate - a.rate || b.n - a.n) : items;
  const top = sorted.slice(0, 12);
  const maxRate = Math.max(...top.map(i => i.rate), 1);
  for (const item of top) {{
    const row = document.createElement("div");
    row.className = "bar-row";
    const pct = Math.min(100, (item.rate / maxRate) * 100);
    const color = item.rate >= 3 ? "#ef4444" : item.rate >= 1.5 ? "#f59e0b" : "#38bdf8";
    row.innerHTML = `
      <div class="bar-label" title="${{item.key}}">${{item.key}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{pct.toFixed(1)}}%;background:${{color}}"></div></div>
      <div class="bar-stat"><b>${{item.rate.toFixed(2)}}%</b> (${{item.def}}/${{item.n}})</div>
    `;
    if (canDrill) {{
      row.addEventListener("click", () => onClickItem(item.key));
    }}
    el.appendChild(row);
  }}
}}

function render() {{
  const rows = filteredLoans();
  const n = rows.length;
  const totalVol = rows.reduce((s,r) => s + r.amt, 0);
  const defCnt = rows.reduce((s,r) => s + r.def, 0);
  const sdefCnt = rows.reduce((s,r) => s + r.sdef, 0);
  const ead = rows.reduce((s,r) => s + r.ead, 0);
  const avgIr = n ? rows.reduce((s,r) => s + r.ir, 0) / n : 0;
  const avgDti = n ? rows.reduce((s,r) => s + r.dti, 0) / n : 0;
  const defRate = n ? (defCnt / n * 100) : 0;

  document.getElementById("activeSummary").textContent = `Showing ${{n.toLocaleString()}} of ${{LOANS.length.toLocaleString()}} loans`;

  const kpis = [
    {{ label: "Total Loans", value: n.toLocaleString(), sub: `${{fmtUSD(totalVol)}} Volume` }},
    {{ label: "Defaulted Loans", value: defCnt.toLocaleString(), sub: `Strict 90+/CO: ${{sdefCnt}}` }},
    {{ label: "Default Rate %", value: defRate.toFixed(2) + "%", sub: "Target < 1.50%" }},
    {{ label: "Exposure at Default", value: fmtUSD(ead), sub: "Remaining Principal" }},
    {{ label: "Avg Interest Rate", value: avgIr.toFixed(2) + "%", sub: `Avg DTI: ${{avgDti.toFixed(2)}}%` }}
  ];
  document.getElementById("kpiRow").innerHTML = kpis.map(k => `
    <div class="kpi">
      <div class="label">${{k.label}}</div>
      <div class="value">${{k.value}}</div>
      <div class="sub">${{k.sub}}</div>
    </div>
  `).join("");

  // Drill 1: Grade -> Sub-Grade -> Purpose
  let d1Rows = rows;
  if (state.d1.length === 0) {{
    document.getElementById("d1Title").textContent = "Drill-Down 1: Credit Grade";
    document.getElementById("d1Back").textContent = "Level 1: Click grade to drill";
    const items = groupStats(d1Rows, r => r.g).sort((a,b) => a.key.localeCompare(b.key));
    renderBars("d1Chart", items, true, k => {{ state.d1.push(k); render(); }}, false);
  }} else if (state.d1.length === 1) {{
    d1Rows = d1Rows.filter(r => r.g === state.d1[0]);
    document.getElementById("d1Title").textContent = `Drill-Down 1: Grade ${{state.d1[0]}} → Sub-Grade`;
    document.getElementById("d1Back").textContent = "← Back to Grades";
    const items = groupStats(d1Rows, r => r.sg).sort((a,b) => a.key.localeCompare(b.key));
    renderBars("d1Chart", items, true, k => {{ state.d1.push(k); render(); }}, false);
  }} else {{
    d1Rows = d1Rows.filter(r => r.g === state.d1[0] && r.sg === state.d1[1]);
    document.getElementById("d1Title").textContent = `Drill-Down 1: ${{state.d1[1]}} → Loan Purpose`;
    document.getElementById("d1Back").textContent = "← Back to Sub-Grades";
    renderBars("d1Chart", groupStats(d1Rows, r => r.p), false, () => {{}}, true);
  }}

  // Drill 2: Risk Band -> Income Band -> Homeownership
  let d2Rows = rows;
  if (state.d2.length === 0) {{
    document.getElementById("d2Title").textContent = "Drill-Down 2: Risk Band";
    document.getElementById("d2Back").textContent = "Level 1: Click band to drill";
    const items = groupStats(d2Rows, r => r.rb).sort((a,b) => a.key.localeCompare(b.key));
    renderBars("d2Chart", items, true, k => {{ state.d2.push(k); render(); }}, false);
  }} else if (state.d2.length === 1) {{
    d2Rows = d2Rows.filter(r => r.rb === state.d2[0]);
    document.getElementById("d2Title").textContent = `Drill-Down 2: ${{state.d2[0]}} → Income Band`;
    document.getElementById("d2Back").textContent = "← Back to Risk Bands";
    renderBars("d2Chart", groupStats(d2Rows, r => r.ib), true, k => {{ state.d2.push(k); render(); }}, true);
  }} else {{
    d2Rows = d2Rows.filter(r => r.rb === state.d2[0] && r.ib === state.d2[1]);
    document.getElementById("d2Title").textContent = `Drill-Down 2: ${{state.d2[1]}} → Homeownership`;
    document.getElementById("d2Back").textContent = "← Back to Income Bands";
    renderBars("d2Chart", groupStats(d2Rows, r => r.h), false, () => {{}}, true);
  }}

  // Drill 3: Issue Month -> State -> Loan Status
  let d3Rows = rows;
  if (state.d3.length === 0) {{
    document.getElementById("d3Title").textContent = "Drill-Down 3: Issue Month";
    document.getElementById("d3Back").textContent = "Level 1: Click month to drill";
    renderBars("d3Chart", groupStats(d3Rows, r => r.m), true, k => {{ state.d3.push(k); render(); }}, false);
  }} else if (state.d3.length === 1) {{
    d3Rows = d3Rows.filter(r => r.m === state.d3[0]);
    document.getElementById("d3Title").textContent = `Drill-Down 3: ${{state.d3[0]}} → Top States`;
    document.getElementById("d3Back").textContent = "← Back to Months";
    renderBars("d3Chart", groupStats(d3Rows, r => r.st), true, k => {{ state.d3.push(k); render(); }}, true);
  }} else {{
    d3Rows = d3Rows.filter(r => r.m === state.d3[0] && r.st === state.d3[1]);
    document.getElementById("d3Title").textContent = `Drill-Down 3: ${{state.d3[0]}} / ${{state.d3[1]}} → Status`;
    document.getElementById("d3Back").textContent = "← Back to States";
    renderBars("d3Chart", groupStats(d3Rows, r => r.ls), false, () => {{}}, true);
  }}

  // Detail Table (top 10 by default flag + risk score)
  const topLoans = [...rows].sort((a,b) => b.def - a.def || b.rs - a.rs).slice(0, 10);
  document.getElementById("detailBody").innerHTML = topLoans.map(r => `
    <tr>
      <td>${{r.id}}</td>
      <td>${{r.sg}}</td>
      <td>${{r.p}}</td>
      <td>${{r.ib}}</td>
      <td>${{fmtUSD(r.amt)}}</td>
      <td>${{r.rs.toFixed(1)}}</td>
      <td><span class="badge ${{r.def ? 'badge-def' : 'badge-ok'}}">${{r.ls}}</span></td>
    </tr>
  `).join("");
}}

initSlicers();
render();
</script>
</body>
</html>
"""
    DASHBOARD_HTML.write_text(html, encoding="utf-8")


def main() -> None:
    df = pd.read_csv(CLEAN_CSV)
    generate_charts(df)
    generate_interactive_html_dashboard(df)
    print(f"Generated 5 charts in {FIG_DIR}")
    print(f"Generated interactive HTML dashboard: {DASHBOARD_HTML}")


if __name__ == "__main__":
    main()
