"""Pydantic models for resume input validation."""

from __future__ import annotations

import re
from typing import List

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from utils.field_rules import (
    normalize_year_input,
    validate_location,
    validate_person_name,
    validate_phone,
    validate_year_field,
)


class WorkExperienceItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    company: str = ""
    role: str = ""
    duration: str = ""
    description: str = ""


class EducationItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    institution: str = ""
    degree: str = ""
    year: str = ""

    @field_validator("year")
    @classmethod
    def year_format(cls, v: str) -> str:
        s = normalize_year_input(str(v or ""))
        err = validate_year_field(s, "Education year")
        if err:
            raise ValueError(err)
        return s


class ProjectItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = ""
    description: str = ""
    tech_stack: str = ""
    link: str = ""


class CertificationItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = ""
    issuer: str = ""
    year: str = ""

    @field_validator("year")
    @classmethod
    def year_format(cls, v: str) -> str:
        s = normalize_year_input(str(v or ""))
        err = validate_year_field(s, "Certification year")
        if err:
            raise ValueError(err)
        return s


class AchievementItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    text: str = ""


class LanguageItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    language: str = ""
    proficiency: str = ""


class VolunteerItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    organization: str = ""
    role: str = ""
    duration: str = ""
    description: str = ""


class ResumeInput(BaseModel):
    full_name: str = Field(..., min_length=1)
    email: EmailStr
    phone: str = Field(..., min_length=1)
    location: str = Field(..., min_length=1)
    professional_summary: str = Field(..., min_length=50)

    work_experience: List[WorkExperienceItem] = Field(default_factory=list)
    education: List[EducationItem] = Field(default_factory=list)
    skills_technical: List[str] = Field(default_factory=list)
    skills_soft: List[str] = Field(default_factory=list)
    skills_tools: List[str] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    certifications: List[CertificationItem] = Field(default_factory=list)
    achievements: List[AchievementItem] = Field(default_factory=list)
    languages: List[LanguageItem] = Field(default_factory=list)
    volunteer: List[VolunteerItem] = Field(default_factory=list)
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""

    @field_validator("full_name", "phone", "location")
    @classmethod
    def strip_required(cls, v: str) -> str:
        if not v or not str(v).strip():
            raise ValueError("must not be empty")
        return str(v).strip()

    @field_validator("professional_summary")
    @classmethod
    def summary_min_length(cls, v: str) -> str:
        s = (v or "").strip()
        if len(s) < 50:
            raise ValueError("Professional summary must be at least 50 characters")
        return s

    @model_validator(mode="after")
    def validate_name_phone_location(self):
        if err := validate_person_name(self.full_name):
            raise ValueError(err)
        if err := validate_phone(self.phone):
            raise ValueError(err)
        if err := validate_location(self.location):
            raise ValueError(err)
        return self


def normalize_tag_list(tags: str | List[str]) -> List[str]:
    if isinstance(tags, list):
        raw = tags
    else:
        raw = re.split(r"[,;\n]+", tags or "")
    return [t.strip() for t in raw if t and str(t).strip()]


def _row_nonempty(row: dict, fields: tuple) -> bool:
    return any(str(row.get(k, "")).strip() for k in fields)


def parse_resume_from_session(state: dict) -> ResumeInput:
    """Build ResumeInput from Streamlit session_state resume dict."""
    def items(key: str, model_cls, field_keys: tuple):
        raw = state.get(key) or []
        out = []
        for row in raw:
            if not isinstance(row, dict):
                continue
            if not _row_nonempty(row, field_keys):
                continue
            try:
                out.append(model_cls(**row))
            except Exception as e:
                raise ValueError(f"{key}: {e}") from e
        return out

    return ResumeInput(
        full_name=state.get("full_name", "").strip(),
        email=state.get("email", "").strip(),
        phone=state.get("phone", "").strip(),
        location=state.get("location", "").strip(),
        professional_summary=state.get("professional_summary", "").strip(),
        work_experience=items(
            "work_experience",
            WorkExperienceItem,
            ("company", "role", "duration", "description"),
        ),
        education=items("education", EducationItem, ("institution", "degree", "year")),
        skills_technical=normalize_tag_list(state.get("skills_technical", [])),
        skills_soft=normalize_tag_list(state.get("skills_soft", [])),
        skills_tools=normalize_tag_list(state.get("skills_tools", [])),
        projects=items(
            "projects",
            ProjectItem,
            ("name", "description", "tech_stack", "link"),
        ),
        certifications=items(
            "certifications",
            CertificationItem,
            ("name", "issuer", "year"),
        ),
        achievements=items("achievements", AchievementItem, ("text",)),
        languages=items("languages", LanguageItem, ("language", "proficiency")),
        volunteer=items(
            "volunteer",
            VolunteerItem,
            ("organization", "role", "duration", "description"),
        ),
        linkedin_url=(state.get("linkedin_url") or "").strip(),
        github_url=(state.get("github_url") or "").strip(),
        portfolio_url=(state.get("portfolio_url") or "").strip(),
    )
