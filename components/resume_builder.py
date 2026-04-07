"""Claude-powered resume content enhancement."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from dotenv import load_dotenv

load_dotenv()



import requests

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
def _call_openrouter(prompt: str) -> str:
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set.")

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
        raise RuntimeError(f"API Error: {response.status_code} - {response.text}")

    data = response.json()

    try:
        return data["choices"][0]["message"]["content"]
    except Exception:
        raise RuntimeError(f"Unexpected API response: {data}")


def _parse_json_block(text: str) -> Dict[str, Any]:
    import re

    if not text:
        raise ValueError("Empty response")

    # Extract JSON object from anywhere in text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON found in response: {text}")

    try:
        return json.loads(match.group())
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}\n{text}")


def enhance_resume_data(
    resume_data: Dict[str, Any],
    job_description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Return a new resume dict with enhanced summary, experience descriptions, and bullet-style text.
    Must remain ATS-friendly: plain text, standard headings concept, no tables/images.
    """
    jd = (job_description or "").strip()
    jd_part = (
        f"Tailor wording to this job description / role when relevant:\n{jd}\n"
        if jd
        else "Improve for general ATS readability and impact.\n"
    )
    prompt = f"""You improve resume content for ATS systems and human readers.

{jd_part}

Input resume as JSON:
{json.dumps(resume_data, indent=2, default=str)}

Rules:
- Output ONLY valid JSON (no markdown). Same keys and array shapes as input.
- professional_summary: compelling, 3-4 sentences max, include keywords from JD if provided.
- work_experience: for each item, rewrite description as bullet lines separated by newline characters (• optional at start of lines). Use strong action verbs and quantified metrics where plausible from context; do not invent employers or dates.
- projects: tighten descriptions; keep tech_stack concise.
- volunteer: same bullet style as experience where description exists.
- achievements: sharpen wording; one achievement per item text field.
- Do not add images, tables, or non-text layout hints.
- Preserve full_name, email, phone, location, urls, education structure, certifications, languages unless clearly improved (fix grammar only).

Return the full updated JSON object only."""

    try:
        enhanced = None

        for _ in range(2):  # retry once
            try:
                text = _call_openrouter(prompt)
                enhanced = _parse_json_block(text)
                break
            except Exception:
                continue

        if enhanced is None:
            return {**resume_data, "_enhance_error": "Failed after retry"}

    # 4. Merge
        merged = {**resume_data, **enhanced}
        merged.pop("_enhance_error", None)

        return merged

    except Exception as e:
        return {**resume_data, "_enhance_error": str(e)}
