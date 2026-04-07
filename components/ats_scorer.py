"""ATS scoring and AI recommendations via Anthropic Claude."""

from __future__ import annotations

import json
import os
import re
import requests
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
if not OPENROUTER_API_KEY:
    raise RuntimeError("OPENROUTER_API_KEY is not set")

def _call_openrouter(prompt: str) -> str:
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "anthropic/claude-3-haiku",
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=30,
    )

    if response.status_code != 200:
        raise RuntimeError(response.text)

    data = response.json()

    try:
        return data["choices"][0]["message"]["content"]
    except Exception:
        raise RuntimeError(f"Bad response: {data}")
    

def _parse_json_block(text: str):
    import json, re

    if not text:
        raise ValueError("Empty response")

    # Try direct JSON
    try:
        return json.loads(text)
    except:
        pass

    # Extract largest JSON block
    matches = re.findall(r"\{.*\}", text, re.DOTALL)

    for m in matches:
        try:
            return json.loads(m)
        except:
            continue

    print("❌ RAW RESPONSE:", text)
    raise ValueError("No valid JSON found")


def _resume_context(resume_data: Dict[str, Any]) -> str:
    import json

    return json.dumps(resume_data, indent=2, default=str)


def compute_ats_score(
    resume_data: Dict[str, Any],
    job_description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Returns dict: overall_score (0-100), breakdown (category -> score), verdict (str),
    formatting_notes (list).
    """
    jd = (job_description or "").strip()
    jd_part = (
        f"Job description / target role:\n{jd}\n"
        if jd
        else "No job description provided — use general industry ATS standards.\n"
    )
    prompt = f"""You are an expert ATS (Applicant Tracking System) analyst.

{jd_part}

Resume data (JSON):
{_resume_context(resume_data)}

Evaluate ATS compatibility. Consider:
- Keyword match with JD (if provided) or common industry keywords for the implied role
- Presence of standard sections (summary, experience, education, skills) and useful optional sections
- Quantified achievements (numbers, percentages, metrics) where applicable
- Strong action verbs in experience bullets
- Formatting compliance: single-column linear text, no tables/images/icons in the document concept, standard headings
- Complete contact information
- Skills relevance

Respond with ONLY valid JSON (no markdown), shape:
{{
  "overall_score": <integer 0-100>,
  "breakdown": {{
    "keyword_match": <0-100>,
    "formatting": <0-100>,
    "completeness": <0-100>,
    "quantified_achievements": <0-100>,
    "action_verbs": <0-100>,
    "skills_relevance": <0-100>
  }},
  "verdict": "Poor" | "Needs Improvement" | "Good" | "Excellent",
  "formatting_notes": ["short note", ...]
}}
Scores must be integers. Verdict mapping: 0-40 Poor, 41-70 Needs Improvement, 71-85 Good, 86-100 Excellent (align verdict with overall_score)."""

    try:
        data = None

        # ✅ RETRY LOGIC
        for _ in range(2):
            try:
                text = _call_openrouter(prompt)
                data = _parse_json_block(text)
                break
            except Exception:
                continue

        if data is None:
            raise ValueError("Failed after retry")

        if not isinstance(data, dict):
            raise ValueError("Invalid ATS response")

        return data

    except Exception as e:
        print("❌ ATS SCORING ERROR:", str(e))  # debug log
        raise RuntimeError(f"ATS scoring failed: {e}")


def generate_recommendations(
    resume_data: Dict[str, Any],
    ats_result: Dict[str, Any],
    job_description: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return list of dicts: section, suggestion, impact (High/Medium/Low), keywords (optional list)."""
    jd = (job_description or "").strip()
    jd_part = f"Job description:\n{jd}\n" if jd else "No JD — give general improvements.\n"
    ats_json = json.dumps(ats_result, indent=2, default=str)
    prompt = f"""You are a resume coach. Prioritize actionable fixes.

{jd_part}
Current ATS-style evaluation:
{ats_json}

Resume:
{_resume_context(resume_data)}

Return ONLY valid JSON array (no markdown) with at least 5 objects. Each object:
{{
  "section": "exact section name e.g. Professional Summary, Experience, Skills",
  "suggestion": "specific actionable edit",
  "impact": "High" | "Medium" | "Low",
  "missing_keywords": ["optional", "only if JD provided and terms are missing"]
}}
Sort by impact (High first). Be specific and mention the section in each suggestion text as well."""

    try:
        data = None

        for _ in range(2):
            try:
                text = _call_openrouter(prompt)
                data = _parse_json_block(text)
                break
            except Exception:
                continue

        if isinstance(data, list):
            return data

        if isinstance(data, dict) and "recommendations" in data:
            return list(data["recommendations"])

        return []
    except Exception as e:
        print("❌ RECOMMENDATION ERROR:", str(e))
        raise RuntimeError(f"Recommendation generation failed: {e}")

def gauge_color(score: int) -> str:
    s = max(0, min(100, int(score)))
    if s <= 40:
        return "#dc3545"
    if s <= 70:
        return "#ffc107"
    return "#28a745"


def circular_gauge_html(score: int, verdict: str) -> str:
    s = max(0, min(100, int(score)))
    color = gauge_color(s)
    # SVG arc: stroke-dasharray for progress
    circ = 2 * 3.14159 * 56
    dash = (s / 100.0) * circ
    return f"""
<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:1rem;">
  <svg width="140" height="140" viewBox="0 0 120 120">
    <circle cx="60" cy="60" r="56" fill="none" stroke="#e9ecef" stroke-width="10"/>
    <circle cx="60" cy="60" r="56" fill="none" stroke="{color}" stroke-width="10"
      stroke-dasharray="{dash} {circ}"
      stroke-linecap="round"
      transform="rotate(-90 60 60)"/>
    <text x="60" y="68" text-anchor="middle" font-size="22" font-weight="700" fill="#212529">{s}</text>
  </svg>
  <div style="margin-top:0.5rem;font-size:1.1rem;font-weight:600;color:{color};">{verdict}</div>
  <div style="font-size:0.85rem;color:#6c757d;">ATS Score (0–100)</div>
</div>
"""
