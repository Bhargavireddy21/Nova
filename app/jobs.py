"""Skill and experience extraction from job descriptions and resumes."""

import html
import re

# Skills to look for in a description. Key is the label shown; value is the regex.
SKILL_PATTERNS: dict[str, str] = {
    "Python": r"\bpython\b",
    "SQL": r"\bsql\b",
    "Java": r"\bjava\b(?!script)",
    "Scala": r"\bscala\b",
    "JavaScript": r"\bjavascript\b",
    "TypeScript": r"\btypescript\b",
    "Spark": r"\b(py)?spark\b",
    "Databricks": r"\bdatabricks\b",
    "Kafka": r"\bkafka\b",
    "Airflow": r"\bairflow\b",
    "dbt": r"\bdbt\b",
    "Snowflake": r"\bsnowflake\b",
    "BigQuery": r"\bbigquery\b",
    "Redshift": r"\bredshift\b",
    "Azure": r"\bazure\b",
    "AWS": r"\baws\b|amazon web services",
    "GCP": r"\bgcp\b|google cloud",
    "Data Factory": r"data factory|\badf\b",
    "Synapse": r"\bsynapse\b",
    "Fabric": r"microsoft fabric",
    "Delta Lake": r"delta lake",
    "Hadoop": r"\bhadoop\b",
    "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b",
    "Terraform": r"\bterraform\b",
    "CI/CD": r"ci/cd|\bcicd\b",
    "Git": r"\bgit\b|github|gitlab",
    "Power BI": r"power ?bi",
    "Tableau": r"\btableau\b",
    "Excel": r"\bexcel\b",
    "Pandas": r"\bpandas\b",
    "ETL/ELT": r"\betl\b|\belt\b",
    "Data Modeling": r"data model(l)?ing|star schema|dimensional model",
    "Machine Learning": r"machine learning|\bml\b",
    "PostgreSQL": r"postgres(ql)?",
    "MongoDB": r"\bmongo(db)?\b",
    "Linux": r"\blinux\b",
    "REST APIs": r"\brest(ful)?\b api|\bapis?\b",
}

_COMPILED = {label: re.compile(rx, re.IGNORECASE) for label, rx in SKILL_PATTERNS.items()}

_EXPERIENCE = re.compile(r"(\d{1,2})\s*\+?\s*(?:-|to)?\s*(?:\d{1,2})?\s*\+?\s*years?", re.IGNORECASE)


def extract_skills(text: str) -> list[str]:
    return [label for label, rx in _COMPILED.items() if rx.search(text or "")]


def extract_experience(text: str) -> str:
    m = _EXPERIENCE.search(text or "")
    return m.group(0).strip() if m else ""


def clean_text(text: str) -> str:
    # Block tags become spaces; inline tags (<b>, <a>...) just disappear so "<b>SQL</b>." stays "SQL.".
    text = re.sub(r"(?i)<\s*(br|/?p|/?div|/?li|/?ul|/?ol|/?h\d|/?tr|/?td|/?section)\b[^>]*>", " ", text or "")
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()
