"""Konfigurasi terpusat untuk pipeline data MIMIC-IV dan JIH CareGuide."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw" / "mimic-iv-clinical-database-demo-2.2"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DICTIONARY_PATH = DATA_DIR / "dictionaries" / "lab_reference_ranges.json"

# Lokasi alternatif tempat dataset MIMIC-IV Demo diletakkan
CANDIDATE_MIMIC_DIRS = [
    DATA_DIR / "mimic",
    DATA_DIR / "mimic" / "mimic-iv-clinical-database-demo-2.2",
    DATA_DIR / "mimic-iv-clinical-database-demo-2.2",
    RAW_DATA_DIR,
    DATA_DIR / "raw" / "mimic-iv-demo-2.2",
    Path(r"D:\SEMESTER 5\metopen\mimic-iv-clinical-database-demo-2.2"),
]

# Pemetaan 10 parameter kritis proyek RS JIH ke itemid resmi MIMIC-IV (d_labitems)
TARGET_LAB_ITEMIDS: dict[str, list[int]] = {
    "po2": [50821],
    "pco2": [50818],
    "ph": [50820],
    "kalium": [50971, 50822],
    "natrium": [50983, 50824],
    "glukosa": [50931, 50809, 52027],
    "laktat": [50813, 52442],
    "trombosit": [51265],
    "hemoglobin": [51222, 50811],
    "troponin": [51003, 51002],
}

# Urutan prioritas itemid bila dalam satu pemeriksaan tersedia lebih dari satu assay
ITEMID_TO_PARAM: dict[int, str] = {
    itemid: param
    for param, ids in TARGET_LAB_ITEMIDS.items()
    for itemid in ids
}

# Definisi jam shift jaga RS JIH Purwokerto
SHIFT_DEFINITIONS = {
    "pagi": "Shift Pagi (07.00 - 14.00)",
    "sore": "Shift Sore (14.00 - 21.00)",
    "malam": "Shift Malam (21.00 - 07.00)",
}


def load_reference_ranges(path: Path = DICTIONARY_PATH) -> dict[str, Any]:
    """Membaca kamus ambang batas laboratorium RS JIH dari folder data/."""
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload.get("referenceRanges", {})


def classify_shift_from_hour(hour: float | int | None) -> str:
    """Mengelompokkan jam pelaporan (0-23) ke Shift Pagi, Sore, atau Malam."""
    if hour is None or hour != hour:  # NaN check
        return "Tidak Diketahui"
    h = int(hour)
    if 7 <= h < 14:
        return SHIFT_DEFINITIONS["pagi"]
    if 14 <= h < 21:
        return SHIFT_DEFINITIONS["sore"]
    return SHIFT_DEFINITIONS["malam"]
