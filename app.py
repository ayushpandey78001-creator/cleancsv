"""CLEANCSV — From Messy Data to Meaningful Data.

Streamlit Frontend for Electromania AI Sprint | Problem Statement 08: Messy CSV Cleaner.
Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from cleancsv import CleanCSVPipeline, CleaningConfig, inspect_csv
from cleancsv.reporter import (
    changes_to_dataframe,
    export_change_report_csv,
    export_change_report_json,
    export_change_report_markdown,
)

SAMPLE_DIR = Path(__file__).parent / "sample_data"
COLUMN_TYPE_OPTIONS = ["date", "phone", "name", "email", "numeric", "id", "text", "ignore"]

st.set_page_config(
    page_title="CLEANCSV — Messy CSV Cleaner",
    page_icon="🧹",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom subtle CSS for clean dashboard polish
st.markdown(
    """
    <style>
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A5F 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 12px;
        color: #F8FAFC;
        margin-bottom: 1.2rem;
    }
    .hero-banner h1 {
        margin: 0;
        font-size: 2rem;
        letter-spacing: 0.04em;
        color: #38BDF8;
    }
    .hero-banner p {
        margin: 0.3rem 0 0 0;
        font-size: 1rem;
        color: #CBD5E1;
    }
    .badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        background: #E0F2FE;
        color: #0369A1;
        margin-right: 0.4rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-banner">
        <h1>CLEANCSV</h1>
        <p>From Messy Data to Meaningful Data &nbsp;·&nbsp; Electromania AI Sprint (PS 08)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------- Sidebar Configuration ----------------
with st.sidebar:
    st.header("Cleaning Rules")
    st.caption("Configure cleaning rules live (built for unseen data & sprint twists).")

    date_pref = st.selectbox(
        "Ambiguous Date Policy (e.g. 03/04/2026)",
        options=["DMY", "MDY", "INFER", "FLAG_ONLY"],
        index=0,
        help="DMY interprets 03/04/2026 as 2026-04-03; MDY as 2026-03-04; INFER learns from unambiguous dates; FLAG_ONLY leaves ambiguous dates untouched for review.",
    )
    flag_ambig = st.checkbox("Flag ambiguous dates in Change Report", value=True)

    st.divider()
    phone_cc = st.text_input("Default Country Code", value="+91")
    phone_fmt = st.selectbox(
        "Phone Output Format",
        options=["E164_SPACED", "E164"],
        format_func=lambda x: "+91 98765 43210 (Spaced)" if x == "E164_SPACED" else "+919876543210 (Compact E.164)",
    )

    st.divider()
    fuzzy_threshold = st.slider(
        "Fuzzy Name Similarity Threshold",
        min_value=70,
        max_value=98,
        value=86,
        help="Higher values require closer spelling matches before merging name variations.",
    )
    normalize_case = st.checkbox("Normalize name capitalization & spacing", value=True)

    st.divider()
    remove_blanks = st.checkbox("Remove completely blank rows", value=True)
    remove_dups = st.checkbox("Remove exact & post-cleaning duplicates", value=True)
    dup_keep = st.radio("Duplicate Retention", options=["first", "last"], horizontal=True)

# ---------------- Data Input ----------------
col_up, col_sample = st.columns([2, 1])
with col_up:
    uploaded = st.file_uploader(
        "Upload a messy CSV file (drag & drop)",
        type=["csv", "txt", "tsv"],
        help="Supports UTF-8, UTF-8-SIG, CP1252, Latin-1 and comma, semicolon, tab, or pipe delimiters.",
    )

with col_sample:
    sample_files = sorted(SAMPLE_DIR.glob("*.csv")) if SAMPLE_DIR.exists() else []
    sample_names = ["— Select a built-in sample dataset —"] + [p.name for p in sample_files]
    selected_sample = st.selectbox("Or load a sample dataset", options=sample_names)

raw_bytes: bytes | None = None
source_name = "dataset"

if uploaded is not None:
    raw_bytes = uploaded.getvalue()
    source_name = Path(uploaded.name).stem
elif selected_sample != sample_names[0]:
    sample_path = SAMPLE_DIR / selected_sample
    raw_bytes = sample_path.read_bytes()
    source_name = sample_path.stem

if raw_bytes is None:
    st.info("Upload a CSV file above or pick a sample dataset to inspect, review, clean, and export.")
    st.stop()

# Reset overrides if a new file is loaded
if st.session_state.get("last_source") != (source_name, len(raw_bytes)):
    st.session_state["last_source"] = (source_name, len(raw_bytes))
    st.session_state["col_overrides"] = {}
    st.session_state["name_overrides"] = {}
    st.session_state["date_cell_overrides"] = {}

# Step 1: Initial Inspection
raw_df, inspection = inspect_csv(raw_bytes, overrides=st.session_state["col_overrides"])

# Build config & run pipeline dynamically so all review/clean tabs stay in sync
config = CleaningConfig(
    date_preference=date_pref,
    flag_ambiguous_dates=flag_ambig,
    default_country_code=phone_cc,
    phone_output_format=phone_fmt,
    name_similarity_threshold=fuzzy_threshold,
    normalize_name_case=normalize_case,
    name_overrides=dict(st.session_state["name_overrides"]),
    remove_blank_rows=remove_blanks,
    remove_duplicates=remove_dups,
    duplicate_keep=dup_keep,
    column_overrides=dict(st.session_state["col_overrides"]),
    date_cell_overrides=dict(st.session_state["date_cell_overrides"]),
)

pipeline = CleanCSVPipeline(config=config)
result = pipeline.run_bytes(raw_bytes)
s = result.summary_stats

# ---------------- Main Tabs ----------------
tab_inspect, tab_review, tab_clean, tab_report = st.tabs(
    [
        "1. Upload & Inspect",
        "2. Review & Overrides",
        "3. Cleaned Data & Analytics",
        "4. Change Report & Export",
    ]
)

# --- TAB 1: UPLOAD & INSPECT ---
with tab_inspect:
    st.markdown(
        f'<span class="badge">Encoding: {inspection.encoding}</span>'
        f'<span class="badge">Delimiter: {repr(inspection.delimiter)}</span>'
        f'<span class="badge">Initial Quality: {inspection.quality_score_before:.1f}%</span>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Original Rows", inspection.row_count)
    m2.metric("Columns", inspection.column_count)
    m3.metric("Blank Rows", inspection.completely_blank_rows)
    m4.metric("Missing Cells", inspection.missing_cells)
    m5.metric("Exact Duplicates", inspection.exact_duplicate_rows)

    st.subheader("Automatic Column Classification (with Manual Override)")
    override_cols = st.columns(min(4, max(1, len(inspection.columns))))
    updated_overrides: Dict[str, str] = dict(st.session_state["col_overrides"])
    for idx, col_name in enumerate(inspection.columns):
        detected_type = inspection.column_types.get(col_name, "text")
        conf = inspection.column_confidences.get(col_name, 0.7)
        with override_cols[idx % len(override_cols)]:
            chosen = st.selectbox(
                f"`{col_name}` ({int(conf * 100)}%)",
                options=COLUMN_TYPE_OPTIONS,
                index=COLUMN_TYPE_OPTIONS.index(detected_type) if detected_type in COLUMN_TYPE_OPTIONS else 6,
                key=f"col_type_{source_name}_{col_name}",
            )
            if chosen != detected_type:
                updated_overrides[col_name] = chosen
    if updated_overrides != st.session_state["col_overrides"]:
        st.session_state["col_overrides"] = updated_overrides
        st.rerun()

    st.subheader("Raw Dataset Preview")
    st.dataframe(raw_df, use_container_width=True, height=340)

# --- TAB 2: REVIEW & OVERRIDES ---
with tab_review:
    st.subheader("Ambiguous Dates Detected (e.g. 03/04/2026)")
    if not result.ambiguous_dates:
        st.success("No ambiguous dates found in this dataset.")
    else:
        st.caption(
            f"Detected {len(result.ambiguous_dates)} ambiguous date cell(s). Override any cell individually below if needed."
        )
        new_date_overrides = dict(st.session_state["date_cell_overrides"])
        for ad in result.ambiguous_dates:
            cell_key = f"{ad['row_index']}:{ad['column']}"
            c1, c2, c3 = st.columns([2, 2, 2])
            c1.markdown(f"**Row {ad['row_index']} · `{ad['column']}`** — Original: `{ad['original_value']}`")
            options = [
                f"Auto ({ad['applied_value']} · {ad['applied_order']})",
                f"DMY → {ad['dmy_interpretation']}",
                f"MDY → {ad['mdy_interpretation']}",
            ]
            pick = c2.selectbox(
                "Resolution",
                options=options,
                key=f"ambig_{source_name}_{cell_key}",
                label_visibility="collapsed",
            )
            if pick.startswith("DMY"):
                new_date_overrides[cell_key] = ad["dmy_interpretation"]
            elif pick.startswith("MDY"):
                new_date_overrides[cell_key] = ad["mdy_interpretation"]
            else:
                new_date_overrides.pop(cell_key, None)
            c3.info(f"DMY: `{ad['dmy_interpretation']}` | MDY: `{ad['mdy_interpretation']}`")
        if new_date_overrides != st.session_state["date_cell_overrides"]:
            st.session_state["date_cell_overrides"] = new_date_overrides
            st.rerun()

    st.divider()
    st.subheader("Fuzzy Name Spelling Clusters")
    if not result.name_clusters:
        st.success("No fuzzy spelling variations detected above the current threshold.")
    else:
        new_name_overrides = dict(st.session_state["name_overrides"])
        for col_name, clusters in result.name_clusters.items():
            st.markdown(f"**Column: `{col_name}`**")
            for canonical, variants in clusters.items():
                col_a, col_b = st.columns([2, 2])
                col_a.write(f"Detected variants: {', '.join(f'`{v}`' for v in variants)}")
                custom_canon = col_b.text_input(
                    f"Canonical name for '{canonical}'",
                    value=canonical,
                    key=f"canon_{source_name}_{col_name}_{canonical}",
                )
                if custom_canon.strip() and custom_canon.strip() != canonical:
                    for v in variants:
                        new_name_overrides[v] = custom_canon.strip()
        if new_name_overrides != st.session_state["name_overrides"]:
            st.session_state["name_overrides"] = new_name_overrides
            st.rerun()

    st.divider()
    st.subheader("Flagged Warnings (Invalid Phones / Unparseable Dates)")
    if not result.flagged_issues:
        st.success("No invalid or flagged entries remain.")
    else:
        st.dataframe(changes_to_dataframe(result.flagged_issues), use_container_width=True)

# --- TAB 3: CLEANED DATA & ANALYTICS ---
with tab_clean:
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Cleaned Rows", s["rows_after"], delta=f"-{s['rows_removed']} removed" if s["rows_removed"] else "0")
    k2.metric("Total Changes", s["total_changes"])
    k3.metric("Blank Rows Removed", s["blank_rows_removed"])
    k4.metric("Duplicates Removed", s["duplicates_removed"])
    delta_q = round(result.quality_score_after - result.quality_score_before, 1)
    k5.metric("Quality Score", f"{result.quality_score_after:.1f}%", delta=f"+{delta_q:.1f}%")

    chart_l, chart_r = st.columns(2)
    with chart_l:
        if s["changes_by_category"]:
            cat_df = pd.DataFrame(
                [{"Category": k.replace("_", " ").title(), "Count": v} for k, v in s["changes_by_category"].items()]
            )
            fig_cat = px.bar(
                cat_df,
                x="Category",
                y="Count",
                color="Category",
                title="Changes Made by Category",
                text_auto=True,
                color_discrete_sequence=px.colors.qualitative.Safe,
            )
            fig_cat.update_layout(showlegend=False, height=340, margin=dict(t=45, b=20, l=20, r=20))
            st.plotly_chart(fig_cat, use_container_width=True)
        else:
            st.info("No changes needed — dataset is already clean.")

    with chart_r:
        fig_gauge = go.Figure(
            go.Bar(
                x=["Before Cleaning", "After Cleaning"],
                y=[result.quality_score_before, result.quality_score_after],
                text=[f"{result.quality_score_before:.1f}%", f"{result.quality_score_after:.1f}%"],
                textposition="outside",
                marker_color=["#F59E0B", "#10B981"],
            )
        )
        fig_gauge.update_layout(
            title="Dataset Quality Score (Before vs After)",
            yaxis=dict(range=[0, 112], title="Quality Score (%)"),
            height=340,
            margin=dict(t=45, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    st.subheader("Cleaned Dataset Preview")
    st.dataframe(result.cleaned_df, use_container_width=True, height=360)

# --- TAB 4: CHANGE REPORT & EXPORT ---
with tab_report:
    st.subheader("Export Deliverables")
    d1, d2, d3, d4 = st.columns(4)
    cleaned_csv_str = result.cleaned_df.to_csv(index=False)
    report_csv_str = export_change_report_csv(result.changes)
    report_json_str = export_change_report_json(result)
    report_md_str = export_change_report_markdown(result)

    d1.download_button(
        "Download Cleaned CSV",
        data=cleaned_csv_str.encode("utf-8"),
        file_name=f"{source_name}_cleaned.csv",
        mime="text/csv",
        use_container_width=True,
        type="primary",
    )
    d2.download_button(
        "Download Change Report (CSV)",
        data=report_csv_str.encode("utf-8"),
        file_name=f"{source_name}_change_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
    d3.download_button(
        "Download Change Report (JSON)",
        data=report_json_str.encode("utf-8"),
        file_name=f"{source_name}_change_report.json",
        mime="application/json",
        use_container_width=True,
    )
    d4.download_button(
        "Download Audit Summary (MD)",
        data=report_md_str.encode("utf-8"),
        file_name=f"{source_name}_change_report.md",
        mime="text/markdown",
        use_container_width=True,
    )

    st.divider()
    st.subheader("Complete Audit Trail (Every Change Logged)")
    changes_df = changes_to_dataframe(result.changes)
    if changes_df.empty:
        st.success("Zero changes recorded.")
    else:
        f1, f2 = st.columns(2)
        cats = ["All"] + sorted(changes_df["category"].unique().tolist())
        statuses = ["All"] + sorted(changes_df["status"].unique().tolist())
        sel_cat = f1.selectbox("Filter by Category", cats)
        sel_status = f2.selectbox("Filter by Status", statuses)

        filtered = changes_df.copy()
        if sel_cat != "All":
            filtered = filtered[filtered["category"] == sel_cat]
        if sel_status != "All":
            filtered = filtered[filtered["status"] == sel_status]

        st.dataframe(filtered, use_container_width=True, height=400)
