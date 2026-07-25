from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Union

SECTION_PATTERNS = {
    "skills": [
        r"^\s*skills\s*:?\s*$",
        r"^\s*technical skills\s*:?\s*$",
        r"^\s*technologies\s*:?\s*$",
        r"^\s*core competencies\s*:?\s*$",
    ],
    "education": [
        r"^\s*education\s*:?\s*$",
        r"^\s*academic background\s*:?\s*$",
        r"^\s*qualifications\s*:?\s*$",
    ],
    "experience": [
        r"^\s*experience\s*:?\s*$",
        r"^\s*work experience\s*:?\s*$",
        r"^\s*professional experience\s*:?\s*$",
        r"^\s*employment history\s*:?\s*$",
    ],
    "projects": [
        r"^\s*projects\s*:?\s*$",
        r"^\s*selected projects\s*:?\s*$",
        r"^\s*project highlights\s*:?\s*$",
        r"^\s*portfolio\s*:?\s*$",
    ],
}

SKILL_ALIASES = {
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "natural language processing": "NLP",
    "nlp": "NLP",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "node": "Node.js",
    "reactjs": "React",
    "react.js": "React",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "css3": "CSS",
    "css": "CSS",
    "html5": "HTML",
    "html": "HTML",
    "c++": "C++",
    "c#": "C#",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "sql": "SQL",
    "nosql": "NoSQL",
}


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def normalize_skill(value: str) -> str:
    if not value:
        return ""

    normalized = re.sub(r"[^a-z0-9+#.]+", " ", value.strip().lower()).strip()
    if not normalized:
        return ""

    if normalized in SKILL_ALIASES:
        return SKILL_ALIASES[normalized]

    for alias, canonical in SKILL_ALIASES.items():
        if normalized == alias:
            return canonical

    if normalized.startswith("react"):
        return "React"
    if normalized.startswith("node"):
        return "Node.js"
    if normalized.startswith("machine learning"):
        return "Machine Learning"
    if normalized.startswith("natural language processing"):
        return "NLP"

    parts = [part for part in normalized.split() if part]
    if not parts:
        return ""
    return " ".join(part.capitalize() for part in parts)


def _is_section_heading(line: str, section: str) -> bool:
    stripped = line.strip().lower()
    if not stripped:
        return False
    for pattern in SECTION_PATTERNS[section]:
        if re.match(pattern, stripped):
            return True
    return False


def _split_section_items(block: str) -> List[str]:
    if not block:
        return []

    cleaned = re.sub(r"\s+", " ", block).strip()
    if not cleaned:
        return []

    items: List[str] = []
    for part in re.split(r"\n|\s*[-•*]\s*|\s*;\s*|\s*,\s*", cleaned):
        piece = part.strip().strip(":-")
        if piece:
            items.append(piece)
    return items


def detect_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"skills": [], "education": [], "experience": [], "projects": []}
    if not text:
        return sections

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    current_section: Optional[str] = None
    current_body: List[str] = []

    def flush() -> None:
        nonlocal current_section, current_body
        if current_section is None:
            return
        joined = " ".join(current_body).strip()
        if joined:
            sections[current_section].append(joined)
        current_section = None
        current_body = []

    for line in lines:
        if _is_section_heading(line, "skills"):
            flush()
            current_section = "skills"
            current_body = []
            continue
        if _is_section_heading(line, "education"):
            flush()
            current_section = "education"
            current_body = []
            continue
        if _is_section_heading(line, "experience"):
            flush()
            current_section = "experience"
            current_body = []
            continue
        if _is_section_heading(line, "projects"):
            flush()
            current_section = "projects"
            current_body = []
            continue

        if current_section is not None:
            current_body.append(line)

    flush()

    if not any(sections.values()):
        # Fallback: try to harvest skills from a line that looks like a skills list.
        for line in lines:
            lowered = line.lower()
            if "skill" in lowered or "technology" in lowered:
                sections["skills"].append(line)
                break

    return sections


def extract_resume_data(text_or_path: Union[str, Path, bytes]) -> Dict[str, object]:
    if isinstance(text_or_path, bytes):
        try:
            text = text_or_path.decode("utf-8")
        except UnicodeDecodeError:
            text = text_or_path.decode("utf-8", errors="ignore")
        return extract_resume_data(text)

    if isinstance(text_or_path, Path):
        return parse_resume_file(text_or_path)

    if isinstance(text_or_path, (str, os.PathLike)):
        # `PathLike` is accepted for typing; handle through the string path case.
        path = Path(text_or_path)
        if path.exists() and path.is_file():
            return parse_resume_file(path)

    text = str(text_or_path or "")
    if not text.strip():
        return {"name": "", "skills": [], "education": [], "experience": [], "projects": [], "errors": ["empty resume text"]}

    sections = detect_sections(text)
    name = ""
    first_lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in first_lines:
        if not any(_is_section_heading(line, section) for section in SECTION_PATTERNS):
            name = line
            break

    skills = []
    for entry in sections["skills"]:
        for item in _split_section_items(entry):
            skill = normalize_skill(item)
            if skill and skill not in skills:
                skills.append(skill)

    if not skills:
        # Extract from the full text as a fallback.
        for line in first_lines:
            if "skill" in line.lower():
                continue
            for item in _split_section_items(line):
                skill = normalize_skill(item)
                if skill and skill not in skills:
                    skills.append(skill)

    return {
        "name": name,
        "skills": skills,
        "education": sections["education"],
        "experience": sections["experience"],
        "projects": sections["projects"],
        "errors": [],
    }


def parse_resume_file(path: Union[str, Path]) -> Dict[str, object]:
    path = Path(path)
    errors: List[str] = []

    if not path.exists() or not path.is_file():
        errors.append("resume file does not exist")
        return {"name": "", "skills": [], "education": [], "experience": [], "projects": [], "errors": errors}

    try:
        if path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError as exc:  # pragma: no cover - exercised when dependency missing
                errors.append(f"pypdf is not installed: {exc}")
                return {"name": "", "skills": [], "education": [], "experience": [], "projects": [], "errors": errors}

            reader = PdfReader(str(path))
            pages = []
            for page in reader.pages:
                extracted = page.extract_text() or ""
                if extracted:
                    pages.append(extracted)
            text = "\n".join(pages)
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception as exc:  # pragma: no cover - defensive
        errors.append(str(exc))
        return {"name": "", "skills": [], "education": [], "experience": [], "projects": [], "errors": errors}

    parsed = extract_resume_data(text)
    parsed["errors"] = errors + list(parsed.get("errors", []))
    return parsed


def parse_resume_pdf(path: Union[str, Path]) -> Dict[str, object]:
    return parse_resume_file(path)


# `os` is imported in the runtime for `PathLike` handling.
import os  # noqa: E402
