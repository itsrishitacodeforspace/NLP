"""Page 7 — Redline & Clause-by-Clause Contract Comparison."""

from __future__ import annotations

import difflib
import html
import json
from pathlib import Path

import streamlit as st

from streamlit_app.api_client import analyse_locally

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC_DIR = PROJECT_ROOT / "data" / "fake_contracts"
SYNTHETIC_INDEX = SYNTHETIC_DIR / "contracts_index.json"

st.set_page_config(
    page_title="Redline Comparison · BharatContract AI",
    page_icon="🔍",
    layout="wide",
)


def _load_index() -> list[dict]:
    if SYNTHETIC_INDEX.exists():
        try:
            return json.loads(SYNTHETIC_INDEX.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _render_diff_html(text1: str, text2: str) -> str:
    lines1 = text1.splitlines()
    lines2 = text2.splitlines()
    matcher = difflib.SequenceMatcher(None, lines1, lines2)
    output = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for line in lines1[i1:i2]:
                output.append(
                    f"<div style='color:#374151;padding:2px 6px;white-space:pre-wrap;font-family:monospace;font-size:13px;'>  {html.escape(line)}</div>"
                )
        elif tag == "delete":
            for line in lines1[i1:i2]:
                output.append(
                    f"<div style='background:#FEE2E2;color:#991B1B;padding:2px 6px;white-space:pre-wrap;font-family:monospace;font-size:13px;'>- {html.escape(line)}</div>"
                )
        elif tag == "insert":
            for line in lines2[j1:j2]:
                output.append(
                    f"<div style='background:#DCFCE7;color:#166534;padding:2px 6px;white-space:pre-wrap;font-family:monospace;font-size:13px;'>+ {html.escape(line)}</div>"
                )
        elif tag == "replace":
            for line in lines1[i1:i2]:
                output.append(
                    f"<div style='background:#FEE2E2;color:#991B1B;padding:2px 6px;white-space:pre-wrap;font-family:monospace;font-size:13px;'>- {html.escape(line)}</div>"
                )
            for line in lines2[j1:j2]:
                output.append(
                    f"<div style='background:#DCFCE7;color:#166534;padding:2px 6px;white-space:pre-wrap;font-family:monospace;font-size:13px;'>+ {html.escape(line)}</div>"
                )

    return "".join(output)


def main() -> None:
    st.title("⚖️ Contract Redline & Comparative Audit")
    st.caption(
        "Compare two contracts side-by-side or inspect unified diffs to detect modified clauses, omitted protections, and risk divergence."
    )

    contracts = _load_index()
    contract_names = [f"{c['category']} #{c['index']:02d}: {c['title']}" for c in contracts]

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Base Contract (A)")
        choice_a = st.selectbox(
            "Select Base Contract",
            options=range(len(contract_names)),
            format_func=lambda i: contract_names[i],
            index=0,
        )
        file_a = PROJECT_ROOT / contracts[choice_a]["file_path"] if contracts else None
        custom_a = st.file_uploader("Or upload Custom Base Contract", type=["txt", "md"], key="file_comp_a")

        if custom_a:
            text_a = custom_a.getvalue().decode("utf-8", errors="replace")
            name_a = custom_a.name
        elif file_a and file_a.exists():
            text_a = file_a.read_text(encoding="utf-8")
            name_a = contracts[choice_a]["title"]
        else:
            text_a = ""
            name_a = "None"
        st.caption(f"Active Base: `{name_a}`")

    with col_b:
        st.subheader("Counterparty / Revised Contract (B)")
        choice_b = st.selectbox(
            "Select Comparison Contract",
            options=range(len(contract_names)),
            format_func=lambda i: contract_names[i],
            index=min(1, len(contract_names) - 1),
        )
        file_b = PROJECT_ROOT / contracts[choice_b]["file_path"] if contracts else None
        custom_b = st.file_uploader(
            "Or upload Custom Revised Contract", type=["txt", "md"], key="file_comp_b"
        )

        if custom_b:
            text_b = custom_b.getvalue().decode("utf-8", errors="replace")
            name_b = custom_b.name
        elif file_b and file_b.exists():
            text_b = file_b.read_text(encoding="utf-8")
            name_b = contracts[choice_b]["title"]
        else:
            text_b = ""
            name_b = "None"
        st.caption(f"Active Revised: `{name_b}`")

    if st.button("🔍 Generate Redline & Risk Comparison", type="primary"):
        if not text_a or not text_b:
            st.warning("Please ensure both contracts have text.")
            return

        with st.spinner("Analyzing both contracts and computing diff..."):
            res_a = analyse_locally(text_a.encode("utf-8"), "Contract_A.txt", jurisdiction="India")
            res_b = analyse_locally(text_b.encode("utf-8"), "Contract_B.txt", jurisdiction="India")

        st.divider()
        st.subheader("📊 Comparative Risk Metric Delta")

        score_a = res_a["contract"]["overall_risk_score"]
        score_b = res_b["contract"]["overall_risk_score"]
        score_diff = score_b - score_a

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric(
                "Base Contract Risk Score",
                f"{score_a:.0f}/100",
                res_a["contract"]["overall_risk_level"].upper(),
            )
        with m2:
            st.metric(
                "Revised Contract Risk Score",
                f"{score_b:.0f}/100",
                delta=f"{score_diff:+.0f} points",
                delta_color="inverse",
            )
        with m3:
            st.metric("Clauses (A vs B)", f"{len(res_a['clauses'])} vs {len(res_b['clauses'])}")
        with m4:
            st.metric("Obligations (A vs B)", f"{len(res_a['obligations'])} vs {len(res_b['obligations'])}")

        st.subheader("📝 Redline Diff Viewer")
        st.markdown(
            """
            <div style='margin-bottom:10px;'>
                <span style='background:#DCFCE7;color:#166534;padding:3px 8px;border-radius:4px;font-size:12px;font-weight:600;'>+ Green: Added in Revised Contract</span>
                <span style='background:#FEE2E2;color:#991B1B;padding:3px 8px;border-radius:4px;font-size:12px;font-weight:600;margin-left:10px;'>- Red: Deleted from Base Contract</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        diff_html = _render_diff_html(text_a, text_b)
        st.markdown(
            f"<div style='border:1px solid #E5E7EB;border-radius:8px;padding:12px;max-height:500px;overflow-y:auto;background:#FAFAFA;'>{diff_html}</div>",
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
