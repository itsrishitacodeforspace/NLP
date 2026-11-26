"""Streamlit Home page — modern UI, multi-modal analysis & synthetic contracts gallery."""

from __future__ import annotations

import json
import time
from pathlib import Path

import streamlit as st

from streamlit_app.api_client import (
    analyse_locally,
    api_base,
    get_job,
    set_api_base,
    set_current_contract_id,
    upload_contract,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DIR = PROJECT_ROOT / "data" / "fake_contracts"
SYNTHETIC_INDEX = SYNTHETIC_DIR / "contracts_index.json"

st.set_page_config(
    page_title="BharatContract AI · Legal Contract Intelligence",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for modern, professional styling
st.markdown(
    """
    <style>
    .main-header {
        background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 50%, #0D9488 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 2.5rem;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #4B5563;
        font-size: 1.1rem;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px;
        text-align: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1E293B;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .feature-pill {
        display: inline-block;
        background: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        margin: 2px 4px 10px 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _load_synthetic_index() -> list[dict]:
    if SYNTHETIC_INDEX.exists():
        try:
            return json.loads(SYNTHETIC_INDEX.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def main() -> None:
    st.markdown('<div class="main-header">BharatContract AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Indian Commercial Contract Intelligence — Risk-Aware Clause Extraction, Obligation Tracking & Statutory Auditing</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div>
            <span class="feature-pill">🇮🇳 Indian Contract Act, 1872 (§27 & §124)</span>
            <span class="feature-pill">⚖️ Arbitration & Conciliation Act (Seat vs Venue)</span>
            <span class="feature-pill">📜 Stamp Duty & TDS Audit</span>
            <span class="feature-pill">🛡️ DPDP Act 2023 Readiness</span>
            <span class="feature-pill">🤖 Hybrid Rule + TF-IDF ML Engine</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.subheader("⚙️ Analysis Configuration")
        current_base = api_base()
        new_base = st.text_input("FastAPI Base URL", value=current_base)
        if new_base and new_base != current_base:
            set_api_base(new_base)
            st.rerun()

        st.divider()
        st.subheader("Contract Context")
        contract_type = st.selectbox(
            "Contract Type",
            options=["MSA", "NDA", "SPA", "Employment", "Vendor", "Lease", "Service", "Consulting", "Other"],
            index=0,
        )
        user_role = st.selectbox(
            "Your Party Perspective",
            options=[
                "Customer",
                "Provider",
                "Employer",
                "Employee",
                "Vendor",
                "Buyer",
                "Seller",
                "Neutral",
            ],
            index=0,
        )
        jurisdiction = st.text_input("Governing Jurisdiction", value="India")
        st.session_state["contract_type"] = contract_type
        st.session_state["user_role"] = user_role
        st.session_state["jurisdiction"] = jurisdiction

        st.divider()
        st.caption("BharatContract AI v0.1.0 • Fail-Closed Provenance • Rule-First Explainability")

    # Tabs for inputs
    tab_synthetic, tab_upload, tab_demo = st.tabs(
        [
            "📚 Synthetic Contracts Library (30/Section)",
            "📤 Upload Contract (PDF / DOCX / TXT)",
            "⚡ Quick MSA Demo",
        ]
    )

    synthetic_contracts = _load_synthetic_index()

    with tab_synthetic:
        st.markdown("### Select from 240 Pre-Generated Synthetic Indian Contracts")
        st.caption(
            "Each category contains 30 comprehensive, realistic fake contracts with Indian corporate CINs, GSTINs, statutory clauses, and diverse risk triggers."
        )

        if not synthetic_contracts:
            st.warning(
                "Synthetic contracts index not found. Run `scripts/generate_fake_contracts.py` to populate."
            )
        else:
            categories = sorted(list({c["category"] for c in synthetic_contracts}))
            selected_cat = st.selectbox("1. Filter by Contract Section / Type", options=categories, index=0)
            cat_contracts = [c for c in synthetic_contracts if c["category"] == selected_cat]

            contract_titles = [
                f"#{c['index']:02d}: {c['title']} ({c['city']}, {c['state']})" for c in cat_contracts
            ]
            selected_title_idx = st.selectbox(
                "2. Choose Contract (1 to 30)",
                options=range(len(contract_titles)),
                format_func=lambda i: contract_titles[i],
            )

            chosen_meta = cat_contracts[selected_title_idx]
            chosen_file = PROJECT_ROOT / chosen_meta["file_path"]

            col_meta1, col_meta2, col_meta3 = st.columns(3)
            with col_meta1:
                st.markdown(f"**First Party:** `{chosen_meta['party_1']}`")
                st.markdown(f"**Second Party:** `{chosen_meta['party_2']}`")
            with col_meta2:
                st.markdown(f"**Date:** `{chosen_meta['effective_date']}`")
                st.markdown(f"**Location:** `{chosen_meta['city']}, {chosen_meta['state']}`")
            with col_meta3:
                st.markdown(f"**Arbitration Seat:** `{chosen_meta['arbitration_seat']}`")
                st.markdown(
                    f"**Liability Capped:** `{'No (Uncapped Risk)' if chosen_meta['has_uncapped_liability'] else 'Yes'}`"
                )

            with st.expander("Preview Contract Raw Text"):
                if chosen_file.exists():
                    st.text(chosen_file.read_text(encoding="utf-8")[:2000] + "\n... [truncated preview]")

            if st.button("🚀 Analyze This Synthetic Contract", type="primary", key="btn_synth"):
                if chosen_file.exists():
                    _handle_upload(st, chosen_file.read_bytes(), chosen_file.name)
                else:
                    st.error("Selected file not found on disk.")

    with tab_upload:
        st.markdown("### Upload Custom Commercial Contract")
        uploaded = st.file_uploader(
            "Drop your contract file here (PDF, DOCX, TXT, Markdown)",
            type=["pdf", "docx", "txt", "md"],
            accept_multiple_files=False,
        )
        if uploaded:
            st.info(f"Loaded: `{uploaded.name}` ({len(uploaded.getvalue()) / 1024:.1f} KB)")
            if st.button("🚀 Analyze Uploaded Document", type="primary", key="btn_upload"):
                _handle_upload(st, uploaded.read(), uploaded.name)

    with tab_demo:
        st.markdown("### One-Click Smoke Demo")
        st.write(
            "Run an instant offline analysis on the bundled Indian Master Services Agreement (`sample_msa.txt`)."
        )
        if st.button("⚡ Run Bundled MSA Demo", type="secondary", key="btn_demo"):
            _run_local(st, PROJECT_ROOT / "data" / "raw" / "sample_msa.txt")

    # Render results summary card if analysis has been performed
    last_result = st.session_state.get("last_result")
    if last_result and isinstance(last_result, dict):
        st.divider()
        st.markdown("### 📊 Active Contract Intelligence Summary")
        contract = last_result.get("contract", {})
        risks = last_result.get("risks", [])
        obligations = last_result.get("obligations", [])
        clauses = last_result.get("clauses", [])

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(
                f'<div class="metric-card"><div class="metric-value">{contract.get("overall_risk_score", 0):.0f}</div>'
                f'<div class="metric-label">Risk Score ({contract.get("overall_risk_level", "low").upper()})</div></div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f'<div class="metric-card"><div class="metric-value">{len(clauses)}</div>'
                f'<div class="metric-label">Segmented Clauses</div></div>',
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                f'<div class="metric-card"><div class="metric-value">{len(obligations)}</div>'
                f'<div class="metric-label">Tracked Obligations</div></div>',
                unsafe_allow_html=True,
            )
        with c4:
            st.markdown(
                f'<div class="metric-card"><div class="metric-value">{len(risks)}</div>'
                f'<div class="metric-label">Risk Triggers</div></div>',
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown("#### Explore Detailed Analysis Pages:")
        nav1, nav2, nav3, nav4, nav5, nav6 = st.columns(6)
        with nav1:
            st.page_link("pages/1_Summary.py", label="Summary & Compliance", icon="📋")
        with nav2:
            st.page_link("pages/2_Clause_Explorer.py", label="Clause Explorer", icon="🔍")
        with nav3:
            st.page_link("pages/3_Obligations.py", label="Obligation Tracker", icon="📌")
        with nav4:
            st.page_link("pages/4_Graph.py", label="Knowledge Graph", icon="🕸️")
        with nav5:
            st.page_link("pages/5_Risk_Review.py", label="Risk Review & Law", icon="⚠️")
        with nav6:
            st.page_link("pages/6_Synthetic_Contracts_Gallery.py", label="All 240 Contracts", icon="📚")


def _handle_upload(st, file_bytes: bytes, filename: str) -> None:
    contract_type = st.session_state.get("contract_type", "Other")
    user_role = st.session_state.get("user_role", "Customer")
    jurisdiction = st.session_state.get("jurisdiction", "India")

    # Try API first with short timeout fallback
    try:
        job = upload_contract(
            file_bytes,
            filename,
            contract_type=contract_type,
            user_role=user_role,
            jurisdiction=jurisdiction,
        )
        progress = st.progress(0.05, text="Queued on FastAPI backend...")
        for _ in range(12):
            j = get_job(job["job_id"])
            p = min(1.0, float(j.get("progress", 0.05)))
            progress.progress(p, text=f"{j.get('status', 'processing')} — {j.get('message', 'Analyzing...')}")
            if j.get("status") == "succeeded":
                set_current_contract_id(
                    j["contract_id"], j.get("result", {}).get("contract", {}).get("title")
                )
                st.session_state["last_result"] = j.get("result")
                progress.progress(1.0, text="Analysis Complete!")
                st.success(f"Analysis successful! Contract ID: `{j['contract_id']}`")
                st.rerun()
                return
            if j.get("status") == "failed":
                progress.progress(1.0, text="Failed")
                st.error(f"Analysis failed: {j.get('error', 'unknown error')}")
                return
            time.sleep(0.5)
        st.warning("API task queued; switching to in-process analyzer for instant response.")
        _run_local_bytes(st, file_bytes, filename)
    except Exception:
        st.info("FastAPI service not reachable; running in-process via BharatContract analyzer engine.")
        _run_local_bytes(st, file_bytes, filename)


def _run_local(st, path: Path) -> None:
    file_bytes = path.read_bytes()
    _run_local_bytes(st, file_bytes, path.name)


def _run_local_bytes(st, file_bytes: bytes, filename: str) -> None:
    progress_bar = st.progress(0.1, text="Extracting and parsing text...")
    start_time = time.time()
    with st.spinner("Analyzing contract with full NLP pipeline..."):
        progress_bar.progress(0.3, text="Segmenting clauses & applying taxonomy...")
        result = analyse_locally(
            file_bytes,
            filename,
            contract_type=st.session_state.get("contract_type", "Other"),
            user_role=st.session_state.get("user_role", "Customer"),
            jurisdiction=st.session_state.get("jurisdiction", "India"),
        )
        progress_bar.progress(0.8, text="Evaluating statutory risks & case law citations...")
        time.sleep(0.1)
        progress_bar.progress(1.0, text="Analysis complete!")

    elapsed = time.time() - start_time
    st.session_state["last_result"] = result
    set_current_contract_id(result["contract"]["contract_id"], result["contract"]["title"])
    st.success(
        f"Successfully analyzed in {elapsed:.2f}s! Overall Risk: {result['contract']['overall_risk_level'].upper()} ({result['contract']['overall_risk_score']:.0f}/100)"
    )
    st.rerun()


if __name__ == "__main__":
    main()
