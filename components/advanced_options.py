"""Advanced export options (sidebar + step 5 section order)."""

from __future__ import annotations
from typing import Any, Dict, List
import streamlit as st

from templates.resume_template import DEFAULT_SECTION_ORDER, section_title


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FONT_CHOICES = ["Helvetica", "Times New Roman", "Arial", "Calibri", "Georgia"]
LINE_SPACING = ["Single", "1.15", "1.5"]
MARGIN_CHOICES = ["narrow", "normal", "wide"]
COLOR_SCHEMES = ["Classic Black", "Navy Blue Headings", "Dark Gray"]

# 🔥 NEW (important)
TEMPLATE_CHOICES = ["standard", "compact_ats"]


# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------

def _init_defaults():

    defaults = {
        "section_order": list(DEFAULT_SECTION_ORDER),
        "font_family": "Helvetica",
        "font_size": 11,
        "line_spacing": "1.15",
        "margin": "normal",
        "color_scheme": "Classic Black",
        "template": "standard",   # 🔥 NEW
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ---------------------------------------------------------------------------
# Section order logic
# ---------------------------------------------------------------------------

def _move(idx: int, delta: int):
    order: List[str] = list(st.session_state.section_order)

    new_idx = idx + delta
    if 0 <= new_idx < len(order):
        order[idx], order[new_idx] = order[new_idx], order[idx]
        st.session_state.section_order = order


def render_section_order_controls():
    _init_defaults()

    st.caption("Move sections up or down (↑ appears earlier on the resume).")

    order = list(st.session_state.section_order)

    for i, key in enumerate(order):
        cols = st.columns([4, 1, 1])

        with cols[0]:
            st.text(f"{i + 1}. {section_title(key)}")

        with cols[1]:
            if st.button("↑", key=f"sec_up_{i}", disabled=(i == 0)):
                _move(i, -1)
                st.rerun()

        with cols[2]:
            if st.button("↓", key=f"sec_dn_{i}", disabled=(i == len(order) - 1)):
                _move(i, 1)
                st.rerun()


# ---------------------------------------------------------------------------
# Sidebar UI
# ---------------------------------------------------------------------------

def render_sidebar_advanced():
    """Font, spacing, margins, colors, template — sidebar panel."""

    _init_defaults()

    with st.sidebar.expander("Advanced options", expanded=False):

        st.selectbox(
            "Resume style",
            TEMPLATE_CHOICES,
            key="template"
        )

        st.selectbox(
            "Font family",
            FONT_CHOICES,
            key="font_family"
        )

        st.slider(
            "Font size (pt)",
            10,
            14,
            key="font_size"
        )

        st.selectbox(
            "Line spacing",
            LINE_SPACING,
            key="line_spacing"
        )

        st.selectbox(
            "Margins",
            MARGIN_CHOICES,
            format_func=lambda x: {
                "narrow": "Narrow (0.5in)",
                "normal": "Normal (1in)",
                "wide": "Wide (1.25in)"
            }[x],
            key="margin"
        )

        st.selectbox(
            "Color scheme",
            COLOR_SCHEMES,
            key="color_scheme"
        )


# ---------------------------------------------------------------------------
# Step 5 UI
# ---------------------------------------------------------------------------

def render_step_advanced_layout():
    st.subheader("Advanced options")

    st.info(
        "Customize layout using sidebar → Advanced options. "
        "Reorder sections below."
    )

    render_section_order_controls()


# ---------------------------------------------------------------------------
# Export Options
# ---------------------------------------------------------------------------

def get_export_options() -> Dict[str, Any]:
    _init_defaults()

    return {
        "font_family": st.session_state.font_family,
        "font_size": float(st.session_state.font_size),
        "line_spacing": st.session_state.line_spacing,
        "margin": st.session_state.margin,
        "color_scheme": st.session_state.color_scheme,
        "section_order": list(st.session_state.section_order),
        "template": st.session_state.template,   # 🔥 CRITICAL
    }