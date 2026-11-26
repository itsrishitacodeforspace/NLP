"""Page 6 — Synthetic Contracts Gallery (240 realistic Indian commercial contracts)."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from streamlit_app.api_client import (
    analyse_locally,
    set_current_contract_id,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC_DIR = PROJECT_ROOT / "data" / "fake_contracts"
SYNTHETIC_INDEX = SYNTHETIC_DIR / "contracts_index.json"

st.set_page_config(
    page_title="Contracts Gallery · BharatContract AI",
    page_icon="📚",
    layout="wide",
)


def _load_index() -> list[dict]:
    if SYNTHETIC_INDEX.exists():
        try:
            return json.loads(SYNTHETIC_INDEX.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def main() -> None:
    st.title("📚 Synthetic Contracts Gallery")
    st.caption(
        "Browse, inspect, and analyze 240 realistic commercial contracts (30 for each contract section/type) generated with Indian statutory compliance."
    )

    contracts = _load_index()
    if not contracts:
        st.warning("No synthetic contracts found. Please run `python scripts/generate_fake_contracts.py`.")
        return

    # Top search and filters
    c_filt1, c_filt2, c_filt3 = st.columns([1, 1, 2])
    with c_filt1:
        categories = ["All Categories"] + sorted(list({c["category"] for c in contracts}))
        sel_cat = st.selectbox("Filter Category", options=categories, index=0)
    with c_filt2:
        cities = ["All Cities"] + sorted(list({c.get("city", "") for c in contracts if c.get("city")}))
        sel_city = st.selectbox("Filter Location", options=cities, index=0)
    with c_filt3:
        search_query = st.text_input(
            "Search Parties, City, or Law", placeholder="e.g. Nexus, Mumbai, Delhi..."
        )

    filtered = contracts
    if sel_cat != "All Categories":
        filtered = [c for c in filtered if c["category"] == sel_cat]
    if sel_city != "All Cities":
        filtered = [c for c in filtered if c.get("city") == sel_city]
    if search_query.strip():
        q = search_query.lower().strip()
        filtered = [
            c
            for c in filtered
            if q in c["title"].lower()
            or q in c["party_1"].lower()
            or q in c["party_2"].lower()
            or q in c.get("city", "").lower()
            or q in c.get("state", "").lower()
            or q in c.get("arbitration_seat", "").lower()
        ]

    st.markdown(f"**Showing {len(filtered)} of {len(contracts)} contracts:**")

    # Display in a grid of cards
    for i in range(0, min(len(filtered), 60), 3):
        cols = st.columns(3)
        for j in range(3):
            idx = i + j
            if idx < len(filtered):
                c = filtered[idx]
                with cols[j]:
                    with st.container(border=True):
                        st.markdown(f"#### {c['category']} #{c['index']:02d}")
                        st.markdown(f"**{c['party_1']}**")
                        st.caption(f"vs. {c['party_2']}")
                        st.markdown(
                            f"📍 {c.get('city', 'India')}, {c.get('state', '')} • 📅 {c.get('effective_date', '2024')}"
                        )
                        st.markdown(f"⚖️ Seat: `{c.get('arbitration_seat', 'India')}`")

                        file_path = PROJECT_ROOT / c["file_path"]
                        if st.button(
                            f"🔍 Analyze Contract #{c['index']:02d}",
                            key=f"btn_card_{c['category']}_{c['index']}",
                        ):
                            if file_path.exists():
                                with st.spinner("Analyzing contract..."):
                                    res = analyse_locally(
                                        file_path.read_bytes(),
                                        file_path.name,
                                        contract_type=c["category"],
                                        user_role="Customer",
                                        jurisdiction="India",
                                    )
                                st.session_state["last_result"] = res
                                set_current_contract_id(
                                    res["contract"]["contract_id"], res["contract"]["title"]
                                )
                                st.success("Analysis complete! Open Summary.")
                                st.page_link("pages/1_Summary.py", label="Go to Summary", icon="📋")
                                st.rerun()

                        with st.expander("View Full Text"):
                            if file_path.exists():
                                st.text(file_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
