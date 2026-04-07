"""HTML resume preview: white background, black text, centered header like classic CV."""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

from templates.resume_template import (
    DEFAULT_SECTION_ORDER,
    build_contact_block,
    build_sections,
)


def build_resume_preview_html(
    data: Dict[str, Any],
    section_order: Optional[List[str]] = None,
) -> str:
    order = section_order or list(DEFAULT_SECTION_ORDER)
    contact = build_contact_block(data)
    sections = build_sections(data, order)

    name = html.escape(contact[0] if contact else str(data.get("full_name", "")))
    rest = [html.escape(x) for x in contact[1:] if str(x).strip()]

    lines: List[str] = [
        '<div class="resume-preview-root" style="background:#ffffff;color:#111111;border:1px solid #cccccc;'
        'border-radius:8px;padding:28px 32px;font-family:Segoe UI,Arial,Helvetica,sans-serif;font-size:14px;'
        'line-height:1.45;max-width:820px;margin:0 auto;">',
        '<div style="text-align:center;margin-bottom:20px;">',
        f'<div style="font-size:22px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;">{name}</div>',
    ]
    for ln in rest:
        lines.append(f'<div style="font-size:13px;margin-top:6px;">{ln}</div>')
    lines.append("</div>")

    for sec in sections:
        title = html.escape(sec.title.upper())
        lines.append(
            '<div style="margin-top:22px;">'
            f'<div style="font-size:12px;font-weight:700;letter-spacing:0.08em;text-align:left;'
            f'border-bottom:1px solid #000000;padding-bottom:4px;margin-bottom:10px;">{title}</div>'
        )
        for line in sec.lines:
            if line.strip():
                lines.append(f'<div style="text-align:left;margin:4px 0;">{html.escape(line)}</div>')
        for sub in sec.subsections:
            h = sub.get("heading", "")
            m = sub.get("meta", "")
            b = sub.get("body", "")
            link = sub.get("link", "")
            if h and m:
                lines.append(
                    '<div style="text-align:left;margin-top:8px;">'
                    f'<span style="font-weight:700;">{html.escape(h)}</span>'
                    '<span style="color:#333;"> &nbsp;|&nbsp; </span>'
                    f'<span>{html.escape(m)}</span></div>'
                )
            elif h:
                lines.append(
                    f'<div style="text-align:left;margin-top:8px;font-weight:700;">{html.escape(h)}</div>'
                )
            elif m:
                lines.append(f'<div style="text-align:left;">{html.escape(m)}</div>')
            if b:
                for para in b.split("\n"):
                    if para.strip():
                        lines.append(
                            '<div style="text-align:left;margin-left:12px;margin-top:4px;">• '
                            f"{html.escape(para.strip())}</div>"
                        )
            if link:
                lines.append(f'<div style="text-align:left;font-size:12px;">{html.escape(link)}</div>')
            lines.append('<div style="height:4px;"></div>')
        lines.append("</div>")

    lines.append("</div>")
    return "\n".join(lines)
