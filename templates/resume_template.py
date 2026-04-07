"""Structured resume layout: section blocks for preview and export."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

DEFAULT_SECTION_ORDER = [
    "professional_summary",
    "work_experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "achievements",
    "languages",
    "volunteer",
]


@dataclass
class ResumeSection:
    key: str
    title: str
    lines: List[str] = field(default_factory=list)
    subsections: List[Dict[str, Any]] = field(default_factory=list)


def _non_empty_experience(items: List[dict]) -> List[dict]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if any(
            str(it.get(k, "")).strip()
            for k in ("company", "role", "duration", "description")
        ):
            out.append(it)
    return out


def _non_empty_education(items: List[dict]) -> List[dict]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if any(str(it.get(k, "")).strip() for k in ("institution", "degree", "year")):
            out.append(it)
    return out


def _non_empty_projects(items: List[dict]) -> List[dict]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if any(str(it.get(k, "")).strip() for k in ("name", "description", "tech_stack", "link")):
            out.append(it)
    return out


def _non_empty_certs(items: List[dict]) -> List[dict]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if any(str(it.get(k, "")).strip() for k in ("name", "issuer", "year")):
            out.append(it)
    return out


def _non_empty_achievements(items: List[dict]) -> List[dict]:
    return [a for a in (items or []) if isinstance(a, dict) and str(a.get("text", "")).strip()]


def _non_empty_languages(items: List[dict]) -> List[dict]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if str(it.get("language", "")).strip():
            out.append(it)
    return out


def _non_empty_volunteer(items: List[dict]) -> List[dict]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if any(
            str(it.get(k, "")).strip()
            for k in ("organization", "role", "duration", "description")
        ):
            out.append(it)
    return out


def build_contact_block(data: dict) -> List[str]:
    """Centered header lines: name; then phone | email | location; then link URLs (sample-style)."""
    name = str(data.get("full_name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    email = str(data.get("email", "")).strip()
    location = str(data.get("location", "")).strip()
    # Order like common resumes: phone | email | location
    core = " | ".join(p for p in (phone, email, location) if p)
    link_parts = []
    for _label, key in (
        ("LinkedIn", "linkedin_url"),
        ("GitHub", "github_url"),
        ("Portfolio", "portfolio_url"),
    ):
        u = str(data.get(key, "")).strip()
        if u:
            link_parts.append(u)
    links_line = " | ".join(link_parts) if link_parts else ""
    out = [name]
    if core:
        out.append(core)
    if links_line:
        out.append(links_line)
    return out


def section_title(key: str) -> str:
    return {
        "professional_summary": "Professional Summary",
        "work_experience": "Experience",
        "education": "Education",
        "skills": "Skills",
        "projects": "Projects",
        "certifications": "Certifications",
        "achievements": "Achievements & Awards",
        "languages": "Languages",
        "volunteer": "Volunteer Work",
    }.get(key, key.replace("_", " ").title())


def build_sections(data: dict, section_order: Optional[List[str]] = None) -> List[ResumeSection]:
    """Build ordered sections; omit empty sections entirely."""
    order = section_order if section_order else list(DEFAULT_SECTION_ORDER)
    sections: List[ResumeSection] = []

    for key in order:
        if key == "professional_summary":
            text = str(data.get("professional_summary", "")).strip()
            if text:
                sections.append(
                    ResumeSection(key=key, title=section_title(key), lines=[text])
                )
        elif key == "work_experience":
            exp = _non_empty_experience(data.get("work_experience", []))
            if exp:
                sub = []
                for e in exp:
                    sub.append(
                        {
                            "heading": f"{e.get('role', '').strip()} — {e.get('company', '').strip()}".strip(
                                " —"
                            ),
                            "meta": str(e.get("duration", "")).strip(),
                            "body": str(e.get("description", "")).strip(),
                        }
                    )
                sections.append(ResumeSection(key=key, title=section_title(key), subsections=sub))
        elif key == "education":
            edu = _non_empty_education(data.get("education", []))
            if edu:
                sub = []
                for e in edu:
                    line = f"{e.get('degree', '').strip()} — {e.get('institution', '').strip()}".strip(" —")
                    yr = str(e.get("year", "")).strip()
                    sub.append({"heading": line, "meta": yr, "body": ""})
                sections.append(ResumeSection(key=key, title=section_title(key), subsections=sub))
        elif key == "skills":
            tech = [t for t in (data.get("skills_technical") or []) if str(t).strip()]
            soft = [t for t in (data.get("skills_soft") or []) if str(t).strip()]
            tools = [t for t in (data.get("skills_tools") or []) if str(t).strip()]
            lines = []
            if tech:
                lines.append("Technical: " + ", ".join(tech))
            if soft:
                lines.append("Soft: " + ", ".join(soft))
            if tools:
                lines.append("Tools: " + ", ".join(tools))
            if lines:
                sections.append(ResumeSection(key=key, title=section_title(key), lines=lines))
        elif key == "projects":
            proj = _non_empty_projects(data.get("projects", []))
            if proj:
                sub = []
                for p in proj:
                    sub.append(
                        {
                            "heading": str(p.get("name", "")).strip(),
                            "meta": str(p.get("tech_stack", "")).strip(),
                            "body": str(p.get("description", "")).strip(),
                            "link": str(p.get("link", "")).strip(),
                        }
                    )
                sections.append(ResumeSection(key=key, title=section_title(key), subsections=sub))
        elif key == "certifications":
            certs = _non_empty_certs(data.get("certifications", []))
            if certs:
                sub = []
                for c in certs:
                    sub.append(
                        {
                            "heading": str(c.get("name", "")).strip(),
                            "meta": f"{c.get('issuer', '')} — {c.get('year', '')}".strip(" —"),
                            "body": "",
                        }
                    )
                sections.append(ResumeSection(key=key, title=section_title(key), subsections=sub))
        elif key == "achievements":
            ach = _non_empty_achievements(data.get("achievements", []))
            if ach:
                lines = ["• " + str(a.get("text", "")).strip() for a in ach]
                sections.append(ResumeSection(key=key, title=section_title(key), lines=lines))
        elif key == "languages":
            langs = _non_empty_languages(data.get("languages", []))
            if langs:
                lines = [
                    f"{l.get('language', '').strip()} — {l.get('proficiency', '').strip()}".strip(" —")
                    for l in langs
                ]
                sections.append(ResumeSection(key=key, title=section_title(key), lines=lines))
        elif key == "volunteer":
            vol = _non_empty_volunteer(data.get("volunteer", []))
            if vol:
                sub = []
                for v in vol:
                    sub.append(
                        {
                            "heading": f"{v.get('role', '').strip()} — {v.get('organization', '').strip()}".strip(
                                " —"
                            ),
                            "meta": str(v.get("duration", "")).strip(),
                            "body": str(v.get("description", "")).strip(),
                        }
                    )
                sections.append(ResumeSection(key=key, title=section_title(key), subsections=sub))

    return sections


def sections_to_plain_text(contact: List[str], sections: List[ResumeSection]) -> str:
    blocks: List[str] = []
    blocks.append("\n".join(contact))
    blocks.append("")
    for sec in sections:
        blocks.append(sec.title.upper())
        blocks.append("")
        for line in sec.lines:
            blocks.append(line)
        for sub in sec.subsections:
            h = sub.get("heading", "")
            m = sub.get("meta", "")
            b = sub.get("body", "")
            link = sub.get("link", "")
            if h:
                blocks.append(h)
            if m:
                blocks.append(m)
            if b:
                for para in b.split("\n"):
                    if para.strip():
                        blocks.append(para.strip())
            if link:
                blocks.append(link)
            blocks.append("")
        if sec.subsections and not sec.lines:
            pass
        elif sec.lines:
            blocks.append("")
    return "\n".join(blocks).strip()
