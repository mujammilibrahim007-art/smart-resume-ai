"""
Professional Resume Generator — Streamlit entry point.

Run from the `resume_generator` directory:

    streamlit run app.py

Do not use `python app.py` for this app — Streamlit must host the script.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from components.advanced_options import get_export_options, render_sidebar_advanced, render_step_advanced_layout
from components.ats_scorer import circular_gauge_html, compute_ats_score, generate_recommendations
from components.exporter import _safe_filename as _safe_filename_first_last, build_docx_bytes, build_pdf_bytes
from components.form import (
    init_session_state,
    render_current_step,
    render_wizard_navigation,
    resume_payload,
    show_wizard_error_if_any,
    validate_mandatory,
)
from templates.preview_html import build_resume_preview_html
from components.resume_builder import enhance_resume_data


def _ensure_min_recommendations(recs: list, resume_data: dict, has_jd: bool) -> list:
    out = list(recs) if recs else []
    pad = [
        {
            "section": "Professional Summary",
            "suggestion": "Tighten your Professional Summary to 3–4 lines with role, years of experience, and 2–3 hard skills that match the role.",
            "impact": "High",
            "missing_keywords": [],
        },
        {
            "section": "Experience",
            "suggestion": "Rewrite each role with action verbs (e.g., Led, Delivered, Reduced) and add metrics (%, $, time) where you can support them.",
            "impact": "High",
            "missing_keywords": [],
        },
        {
            "section": "Skills",
            "suggestion": "Group skills by theme and mirror phrasing from the job description when a JD is available.",
            "impact": "Medium",
            "missing_keywords": [],
        },
        {
            "section": "Education & Certifications",
            "suggestion": "Add relevant certifications or coursework if they strengthen fit for the target role.",
            "impact": "Medium",
            "missing_keywords": [],
        },
        {
            "section": "Formatting",
            "suggestion": "Keep a single-column flow, standard headings (Experience, Education, Skills), and avoid graphics or tables for ATS.",
            "impact": "Low",
            "missing_keywords": [],
        },
    ]
    i = 0
    while len(out) < 5 and i < len(pad):
        out.append(pad[i])
        i += 1
    return out


def _impact_badge(impact: str) -> str:
    imp = (impact or "Medium").strip()
    color = {"High": "#dc3545", "Medium": "#fd7e14", "Low": "#6c757d"}.get(imp, "#6c757d")
    return f'<span style="background:{color};color:white;padding:2px 8px;border-radius:4px;font-size:0.75rem;">{imp}</span>'


def render_step_generate():
    st.subheader("Step 6: Generate, ATS score & export")

    if st.session_state.pop("show_gen_toast", False):
        st.success("Done. Review score, suggestions, and preview below.")

    err = validate_mandatory()
    if err:
        st.error(f"Complete required fields (Step 1): {err}")

    gen_clicked = st.button(
        "Generate resume, ATS score & recommendations",
        type="primary",
        key="btn_generate",
        disabled=bool(err),
    )

    if gen_clicked and not err:
        base = resume_payload()
        jd = (st.session_state.job_description or "").strip()

        # ------------------ ENHANCE ------------------
        with st.spinner("Enhancing resume with AI…"):
            try:
                enhanced = enhance_resume_data(base, jd or None)
            except Exception as e:
                st.warning(f"Enhancement failed: {e}. Using original.")
                enhanced = dict(base)

        if isinstance(enhanced, dict) and enhanced.get("_enhance_error"):
            st.warning(enhanced["_enhance_error"])
            enhanced.pop("_enhance_error", None)

        st.session_state.generated_resume = enhanced

        # ------------------ ATS SCORE ------------------
        ats = None
        with st.spinner("Computing ATS score…"):
            try:
                ats = compute_ats_score(enhanced, jd or None)
                st.session_state.ats_result = ats
            except Exception as e:
                st.error(f"ATS scoring failed: {e}")
                return

        # ------------------ RECOMMENDATIONS ------------------
        recs = []
        if ats:
            with st.spinner("Generating recommendations…"):
                try:
                    recs = generate_recommendations(enhanced, ats, jd or None)
                except Exception as e:
                    st.error(f"Recommendation generation failed: {e}")
                    return

        st.session_state.recommendations = _ensure_min_recommendations(
            recs, enhanced, bool(jd)
        )

        st.session_state.show_gen_toast = True
        st.rerun()

    # ------------------ DISPLAY ------------------

    gen = st.session_state.get("generated_resume")
    if not gen:
        st.caption("Click generate to proceed.")
        return

    ats = st.session_state.get("ats_result") or {}
    score = int(ats.get("overall_score", 0))
    verdict = str(ats.get("verdict", "Needs Improvement"))

    st.markdown("### ATS score")
    col_g, col_b = st.columns([1, 2])

    with col_g:
        st.markdown(circular_gauge_html(score, verdict), unsafe_allow_html=True)

    with col_b:
        bd = ats.get("breakdown") or {}
        for k, v in bd.items():
            label = k.replace("_", " ").title()
            st.write(f"{label}: **{v}** / 100")
            st.progress(v / 100)

    # ------------------ RECOMMENDATIONS ------------------
    st.markdown("### AI recommendations")

    recs = st.session_state.get("recommendations") or []
    for r in recs:
        st.markdown(
            f"**{r.get('section')}** — {r.get('suggestion')}"
        )

    # ------------------ PREVIEW ------------------
    opts = get_export_options()

    st.markdown("### Preview")
    prev_html = build_resume_preview_html(gen, opts.get("section_order"))
    st.markdown(prev_html, unsafe_allow_html=True)

    # ------------------ EXPORT ------------------
    st.markdown("### Export")

    try:
        pdf_bytes = build_pdf_bytes(gen, opts)
        docx_bytes = build_docx_bytes(gen, opts)

        base_name = _safe_filename_first_last(gen.get("full_name") or "Resume")

        st.download_button("Download PDF", pdf_bytes, f"{base_name}.pdf")
        st.download_button("Download DOCX", docx_bytes, f"{base_name}.docx")

    except Exception as e:
        st.error(f"Export failed: {e}")

def main():
    st.set_page_config(page_title="SmartResume AI", layout="wide")
    init_session_state()
    render_sidebar_advanced()

    st.title("SmartResume AI")
    st.caption("ATS-aware resume builder with Claude-powered scoring and export.")

    show_wizard_error_if_any()

    step = st.session_state.wizard_step
    titles = {
        1: "Basic information",
        2: "Work experience",
        3: "Skills, education & more",
        4: "Job description",
        5: "Advanced options",
        6: "Generate & export",
    }
    st.subheader(f"Step {step}/6 — {titles.get(step, '')}")
    render_wizard_navigation()

    if step == 6:
        render_step_generate()
    else:
        render_current_step()

    st.divider()
    st.caption(
        f"Progress: step {step} of 6 · Font and layout: sidebar → **Advanced options**"
    )


# Streamlit executes the whole file on each run; call main() here — not via a nested
# `streamlit run` subprocess (that caused multiple processes and endless "loading").
main()
