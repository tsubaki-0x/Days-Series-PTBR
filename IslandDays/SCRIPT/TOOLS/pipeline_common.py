from __future__ import annotations

import hashlib
from pathlib import Path

PIPELINE_ROOT = Path(__file__).resolve().parents[1]
INPUT_ROMFS = PIPELINE_ROOT / "INPUT" / "romfs"
XML_ROOT = PIPELINE_ROOT / "XML_PARA_TRADUZIR"
OUTPUT_ROOT = PIPELINE_ROOT / "OUTPUT"
REPORT_ROOT = PIPELINE_ROOT / "REPORTS"
PLAN_PATH = PIPELINE_ROOT / "DATA" / "ptbr_font_remap_plan.json"

EXPECTED_SCRIPT_FILES = 282
EXPECTED_XML_FILES = 281
EXPECTED_LINES = 19401
EXPECTED_TRANSLATABLE = 15783
EXPECTED_COMMON_ARC_SIZE = 3573288
EXPECTED_COMMON_ARC_SHA256 = "649abd77cdcea2b3b277dd0e12e9f509e001a4d8929352b81f8dd8cf6e6e40c9"
EXPECTED_FONT_SHA256 = "70f9b34c627847f20041f6d5f17379200a703cd9cb4376d93ddb01d5ec0a3e55"
TITLE_ID = "0004000000120800"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def resolve_script_j(romfs: Path = INPUT_ROMFS) -> Path:
    candidates = [romfs / "Script" / "script_j", romfs / "script_j", romfs]
    for p in candidates:
        if p.is_dir() and (p / "ev_pr000.txt").is_file():
            return p
    raise ValueError(
        "Script/script_j não encontrado. Coloque o RomFS extraído em SCRIPT/INPUT/romfs/."
    )


def classify_line(line: str) -> tuple[str, bool]:
    s = line.strip()
    if not s:
        return "blank", True
    if s.startswith(";"):
        return "comment", True
    if s.startswith("＊"):
        return "locked_header", True
    return "text", False


def detect_eol(data: bytes) -> str:
    if b"\r\n" in data:
        return "CRLF"
    if b"\n" in data:
        return "LF"
    return "none"


def newline_bytes(label: str) -> bytes:
    return b"\r\n" if label == "CRLF" else b"\n"
