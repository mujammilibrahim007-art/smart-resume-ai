"""Multi-step resume input form with session state."""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

import streamlit as st

from components.advanced_options import render_step_advanced_layout
from utils.field_rules import validate_text_with_letters, validate_year_field
from utils.validator import parse_resume_from_session


def init_session_state():
    if "wizard_step" not in st.session_state:
        st.session_state.wizard_step = 1
    if "job_description" not in st.session_state:
        st.session_state.job_description = ""

    # Toggles for optional blocks
    toggles = [
        ("include_experience", True),
        ("include_education", True),
        ("include_skills", True),
        ("include_projects", True),
        ("include_certifications", True),
        ("include_achievements", True),
        ("include_languages", True),
        ("include_volunteer", True),
        ("include_urls", True),
    ]
    for k, v in toggles:
        if k not in st.session_state:
            st.session_state[k] = v

    # Core fields
    for k, v in [
        ("full_name", ""),
        ("email", ""),
        ("phone", ""),
        ("location", ""),
        ("professional_summary", ""),
        ("linkedin_url", ""),
        ("github_url", ""),
        ("portfolio_url", ""),
    ]:
        if k not in st.session_state:
            st.session_state[k] = v

    # Repeatables (single empty row defaults)
    def rid_row(d: Dict[str, Any]) -> Dict[str, Any]:
        if "_rid" not in d:
            d["_rid"] = str(uuid.uuid4())
        return d

    if "work_experience" not in st.session_state:
        st.session_state.work_experience = [
            rid_row({"company": "", "role": "", "duration": "", "description": ""})
        ]
    if "education" not in st.session_state:
        st.session_state.education = [rid_row({"institution": "", "degree": "", "year": ""})]
    if "projects" not in st.session_state:
        st.session_state.projects = [
            rid_row({"name": "", "description": "", "tech_stack": "", "link": ""})
        ]
    if "certifications" not in st.session_state:
        st.session_state.certifications = [rid_row({"name": "", "issuer": "", "year": ""})]
    if "achievements" not in st.session_state:
        st.session_state.achievements = [rid_row({"text": ""})]
    if "languages" not in st.session_state:
        st.session_state.languages = [rid_row({"language": "", "proficiency": ""})]
    if "volunteer" not in st.session_state:
        st.session_state.volunteer = [
            rid_row({"organization": "", "role": "", "duration": "", "description": ""})
        ]

    if "skills_technical" not in st.session_state:
        st.session_state.skills_technical = []
    if "skills_soft" not in st.session_state:
        st.session_state.skills_soft = []
    if "skills_tools" not in st.session_state:
        st.session_state.skills_tools = []

    # Advanced defaults (used by advanced_options)
    if "opt_font" not in st.session_state:
        st.session_state.opt_font = "Helvetica"
    if "opt_font_size" not in st.session_state:
        st.session_state.opt_font_size = 11
    if "opt_line" not in st.session_state:
        st.session_state.opt_line = "1.15"
    if "opt_margin_lbl" not in st.session_state:
        st.session_state.opt_margin_lbl = "Normal (1in)"
    if "opt_color" not in st.session_state:
        st.session_state.opt_color = "Classic Black"
    if "opt_layout" not in st.session_state:
        st.session_state.opt_layout = "Single Column"


def _strip_internal(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{k: v for k, v in row.items() if not str(k).startswith("_")} for row in rows]


def resume_payload() -> Dict[str, Any]:
    """Build dict for export / API from session (respect include_* toggles)."""
    p: Dict[str, Any] = {
        "full_name": st.session_state.full_name,
        "email": st.session_state.email,
        "phone": st.session_state.phone,
        "location": st.session_state.location,
        "professional_summary": st.session_state.professional_summary,
        "linkedin_url": st.session_state.linkedin_url if st.session_state.include_urls else "",
        "github_url": st.session_state.github_url if st.session_state.include_urls else "",
        "portfolio_url": st.session_state.portfolio_url if st.session_state.include_urls else "",
        "work_experience": _strip_internal(st.session_state.work_experience)
        if st.session_state.include_experience
        else [],
        "education": _strip_internal(st.session_state.education) if st.session_state.include_education else [],
        "skills_technical": st.session_state.skills_technical if st.session_state.include_skills else [],
        "skills_soft": st.session_state.skills_soft if st.session_state.include_skills else [],
        "skills_tools": st.session_state.skills_tools if st.session_state.include_skills else [],
        "projects": _strip_internal(st.session_state.projects) if st.session_state.include_projects else [],
        "certifications": _strip_internal(st.session_state.certifications)
        if st.session_state.include_certifications
        else [],
        "achievements": _strip_internal(st.session_state.achievements)
        if st.session_state.include_achievements
        else [],
        "languages": _strip_internal(st.session_state.languages) if st.session_state.include_languages else [],
        "volunteer": _strip_internal(st.session_state.volunteer) if st.session_state.include_volunteer else [],
    }
    return p


def validate_mandatory() -> Optional[str]:
    """Step 1 + global Pydantic checks (name, phone, location, summary, email, years in lists)."""
    try:
        parse_resume_from_session(st.session_state)
        return None
    except Exception as e:
        return str(e)


def validate_for_step(step: int) -> Optional[str]:
    """Validation when leaving a wizard step (Next)."""

    # ---------------- STEP 1 ----------------
    if step == 1:
        return validate_mandatory()

    # ---------------- STEP 2 ----------------
    if step == 2 and st.session_state.include_experience:
        for i, row in enumerate(st.session_state.work_experience):
            if not any(str(row.get(k, "")).strip() for k in ("company", "role", "duration", "description")):
                continue

            if err := validate_text_with_letters(
                str(row.get("company", "")), f"Experience #{i + 1} company", required=False
            ):
                return err

            if err := validate_text_with_letters(
                str(row.get("role", "")), f"Experience #{i + 1} role", required=False
            ):
                return err

    # ---------------- STEP 3 (🔥 MAIN FIX) ----------------
    if step == 3:
        errors = []

        # EDUCATION (mandatory if enabled)
        if st.session_state.include_education:
            edu = st.session_state.education
            if not any(e.get("institution", "").strip() for e in edu):
                errors.append("Education")

        # SKILLS (mandatory)
        if st.session_state.include_skills:
            tech = [s for s in st.session_state.skills_technical if s.strip()]
            soft = [s for s in st.session_state.skills_soft if s.strip()]
            tools = [s for s in st.session_state.skills_tools if s.strip()]

            if not (tech or soft or tools):
                errors.append("Skills")

        # LANGUAGES (mandatory)
        if st.session_state.include_languages:
            langs = st.session_state.languages
            if not any(l.get("language", "").strip() for l in langs):
                errors.append("Languages")

        # LINKEDIN (mandatory)
        if st.session_state.include_urls:
            if not st.session_state.linkedin_url.strip():
                errors.append("LinkedIn URL")

        # Certifications year validation (existing logic)
        if st.session_state.include_certifications:
            for i, row in enumerate(st.session_state.certifications):
                if not any(str(row.get(k, "")).strip() for k in ("name", "issuer", "year")):
                    continue
                if err := validate_year_field(str(row.get("year", "")), f"Certification #{i + 1} year"):
                    return err

        if errors:
            return ", ".join(errors)

    return None


def _ensure_rid(row: Dict[str, Any]):
    if "_rid" not in row:
        row["_rid"] = uuid.uuid4().hex[:10]


def _render_repeatable(
    label: str,
    state_key: str,
    fields: List[tuple],
    empty_template: Dict[str, str],
):
    st.markdown(f"**{label}**")
    rows: List[Dict[str, Any]] = st.session_state[state_key]
    for i, row in enumerate(rows):
        _ensure_rid(row)
        rid = row["_rid"]
        st.caption(f"{label} #{i + 1}")
        for fname, flabel, ftype in fields:
            wkey = f"{state_key}_{rid}_{fname}"
            if ftype == "text":
                row[fname] = st.text_input(flabel, value=row.get(fname, ""), key=wkey)
            elif ftype == "year":
                row[fname] = st.text_input(
                    f"{flabel} (4-digit or range, e.g. 2024 or 2020-2024)",
                    value=str(row.get(fname, "")),
                    key=wkey,
                    max_chars=16,
                    placeholder="2024",
                )
            else:
                row[fname] = st.text_area(flabel, value=row.get(fname, ""), height=100, key=wkey)
        c1, _ = st.columns(2)
        with c1:
            if st.button("Remove", key=f"rm_{state_key}_{rid}", disabled=len(rows) <= 1):
                rows.pop(i)
                st.session_state[state_key] = rows
                st.rerun()
        st.divider()
    if st.button(f"Add {label}", key=f"add_{state_key}"):
        new_r = {**empty_template}
        _ensure_rid(new_r)
        rows.append(new_r)
        st.session_state[state_key] = rows
        st.rerun()


def render_step_basic():
    st.subheader("Step 1: Basic information")
    st.session_state.full_name = st.text_input("Full name *", st.session_state.full_name)
    st.session_state.email = st.text_input("Email address *", st.session_state.email)
    st.session_state.phone = st.text_input("Phone number *", st.session_state.phone)
    st.session_state.location = st.text_input("Location (City, Country) *", st.session_state.location)
    st.session_state.professional_summary = st.text_area(
        "Professional summary * (min 50 characters)",
        st.session_state.professional_summary,
        height=160,
    )
    n = len(st.session_state.professional_summary.strip())
    st.caption(f"Characters: {n} / minimum 50")


def render_step_experience():
    st.subheader("Step 2: Work experience")
    st.session_state.include_experience = st.toggle(
        "Include work experience on resume",
        value=st.session_state.include_experience,
    )
    if st.session_state.include_experience:
        _render_repeatable(
            "Work experience",
            "work_experience",
            [
                ("company", "Company", "text"),
                ("role", "Role / title", "text"),
                ("duration", "Duration", "text"),
                ("description", "Description", "area"),
            ],
            {"company": "", "role": "", "duration": "", "description": ""},
        )


def render_step_skills_others():
    st.subheader("Step 3: Skills, education, and more")

    # Show error ONLY after clicking Next
    err = st.session_state.get("wizard_error")
    if err:
        st.error(f"Required fields missing: {err}")

    # ---------------- EDUCATION ----------------
    st.session_state.include_education = st.toggle(
        "Include education",
        value=st.session_state.include_education,
    )

    if st.session_state.include_education:
        _render_repeatable(
            "Education",
            "education",
            [
                ("institution", "Institution", "text"),
                ("degree", "Degree", "text"),
                ("year", "Year", "year"),
            ],
            {"institution": "", "degree": "", "year": ""},
        )

    # ---------------- SKILLS ----------------
    st.session_state.include_skills = st.toggle(
        "Include skills",
        value=st.session_state.include_skills,
    )

    if st.session_state.include_skills:
        st.markdown("**Skills** — enter comma-separated tags.")

        tech = st.text_input(
            "Technical skills",
            ", ".join(st.session_state.skills_technical),
        )
        soft = st.text_input(
            "Soft skills",
            ", ".join(st.session_state.skills_soft),
        )
        tools = st.text_input(
            "Tools",
            ", ".join(st.session_state.skills_tools),
        )

        from utils.validator import normalize_tag_list

        st.session_state.skills_technical = normalize_tag_list(tech)
        st.session_state.skills_soft = normalize_tag_list(soft)
        st.session_state.skills_tools = normalize_tag_list(tools)

    # ---------------- PROJECTS ----------------
    st.session_state.include_projects = st.toggle(
        "Include projects",
        value=st.session_state.include_projects,
    )

    if st.session_state.include_projects:
        _render_repeatable(
            "Project",
            "projects",
            [
                ("name", "Name", "text"),
                ("description", "Description", "area"),
                ("tech_stack", "Tech stack", "text"),
                ("link", "Link", "text"),
            ],
            {"name": "", "description": "", "tech_stack": "", "link": ""},
        )

    # ---------------- CERTIFICATIONS ----------------
    st.session_state.include_certifications = st.toggle(
        "Include certifications",
        value=st.session_state.include_certifications,
    )

    if st.session_state.include_certifications:
        _render_repeatable(
            "Certification",
            "certifications",
            [
                ("name", "Name", "text"),
                ("issuer", "Issuer", "text"),
                ("year", "Year", "year"),
            ],
            {"name": "", "issuer": "", "year": ""},
        )

    # ---------------- ACHIEVEMENTS ----------------
    st.session_state.include_achievements = st.toggle(
        "Include achievements & awards",
        value=st.session_state.include_achievements,
    )

    if st.session_state.include_achievements:
        _render_repeatable(
            "Achievement",
            "achievements",
            [("text", "Achievement", "area")],
            {"text": ""},
        )

    # ---------------- LANGUAGES ----------------
    st.session_state.include_languages = st.toggle(
        "Include languages",
        value=st.session_state.include_languages,
    )

    if st.session_state.include_languages:
        _render_repeatable(
            "Language",
            "languages",
            [
                ("language", "Language", "text"),
                ("proficiency", "Proficiency level", "text"),
            ],
            {"language": "", "proficiency": ""},
        )

    # ---------------- VOLUNTEER ----------------
    st.session_state.include_volunteer = st.toggle(
        "Include volunteer work",
        value=st.session_state.include_volunteer,
    )

    if st.session_state.include_volunteer:
        _render_repeatable(
            "Volunteer role",
            "volunteer",
            [
                ("organization", "Organization", "text"),
                ("role", "Role", "text"),
                ("duration", "Duration", "text"),
                ("description", "Description", "area"),
            ],
            {"organization": "", "role": "", "duration": "", "description": ""},
        )

    # ---------------- URLS ----------------
    st.session_state.include_urls = st.toggle(
        "Include LinkedIn / GitHub / portfolio links",
        value=st.session_state.include_urls,
    )

    if st.session_state.include_urls:
        st.session_state.linkedin_url = st.text_input(
            "LinkedIn URL *", st.session_state.linkedin_url
        )
        st.session_state.github_url = st.text_input(
            "GitHub URL", st.session_state.github_url
        )
        st.session_state.portfolio_url = st.text_input(
            "Portfolio URL", st.session_state.portfolio_url
        )


def render_step_job_description():
    st.subheader("Step 4: Job description (optional)")
    st.session_state.job_description = st.text_area(
        "Paste job description or enter target job role",
        st.session_state.job_description,
        height=220,
        placeholder="Paste a job posting or describe the role you are targeting for tailored keywords and ATS scoring.",
    )


def render_wizard_navigation():
    step = st.session_state.wizard_step
    st.progress(step / 6.0)

    err = validate_for_step(step)
    next_disabled = False

    c1, c2, c3 = st.columns([1, 2, 1])

    with c1:
        if step > 1 and st.button("← Back", key="wizard_back"):
            st.session_state.wizard_step = step - 1
            st.rerun()

    with c3:
        if step < 6:
            if st.button("Next →", key="wizard_next"):
                err = validate_for_step(step)
                
                if err:
                    st.session_state["wizard_error"] = err
                    st.rerun()

                st.session_state.pop("wizard_error", None)
                st.session_state.wizard_step = step + 1
                st.rerun()


def show_wizard_error_if_any():
    err = st.session_state.pop("wizard_error", None)
    if err:
        st.error(f"Please fix the following before continuing: {err}")


def render_current_step():
    step = st.session_state.wizard_step
    if step == 1:
        render_step_basic()
    elif step == 2:
        render_step_experience()
    elif step == 3:
        render_step_skills_others()
    elif step == 4:
        render_step_job_description()
    elif step == 5:
        render_step_advanced_layout()
    elif step == 6:
        pass  # generated in app.py
