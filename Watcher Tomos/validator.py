from __future__ import annotations

import re
import unicodedata
from pathlib import Path


IGNORED_TOKENS = {
    "ct",
    "dicom",
    "tomo",
    "tomografia",
    "tomografias",
}


def normalize_person_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(char for char in normalized if not unicodedata.combining(char))
    collapsed = re.sub(r"\s+", " ", ascii_text)
    return collapsed.strip().casefold()


def is_exam_directory(path: str | Path) -> bool:
    candidate = Path(path)
    return candidate.is_dir() and not candidate.name.startswith(".")


def extract_patient_name(folder_name: str) -> str:
    cleaned = folder_name.strip()
    cleaned = re.sub(r"[_-]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)

    tokens = []
    for token in cleaned.split(" "):
        token_text = token.strip()
        if not token_text:
            continue

        normalized = normalize_person_name(token_text)
        if normalized in IGNORED_TOKENS:
            continue

        if token_text.isdigit() and len(token_text) >= 4:
            continue

        tokens.append(token_text)

    patient_name = " ".join(tokens).strip()
    if not patient_name:
        raise ValueError(f"Nao foi possivel extrair o nome do paciente da pasta '{folder_name}'.")

    return patient_name