#!/usr/bin/env python3
"""Codec PT-BR para o runtime textual de Island Days."""
from __future__ import annotations

import json
from pathlib import Path

CONSERVATIVE_TEMP_PAYLOAD = 136
CONTROL_TOKEN = "{br}"
SUPPORTED_PLAN_FORMATS = {
    "islanddays-ptbr-font-remap-plan-v1",
    "islanddays-ptbr-font-remap-plan-v2",
    "islanddays-ptbr-font-remap-plan-v3",
}


def load_remap(plan_path: Path) -> dict[str, str]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("format") not in SUPPORTED_PLAN_FORMATS:
        raise ValueError("plano de remapeamento inválido")
    return {item["target_char"]: item["donor_char"] for item in plan["remap"]}


def normalize_quotes(text: str) -> str:
    text = text.replace("“", '"').replace("”", '"')
    text = text.replace("‘", "'").replace("’", "'").replace("`", "'")
    out: list[str] = []
    opened = False
    for ch in text:
        if ch == '"':
            out.append("「" if not opened else "」")
            opened = not opened
        elif ch == "「":
            out.append(ch)
            opened = True
        elif ch == "」":
            out.append(ch)
            opened = False
        else:
            out.append(ch)
    if opened:
        out.append("」")
    return "".join(out)


def normalize_editor_segment(text: str) -> str:
    text = text.replace("\u00A0", " ").replace("\t", " ")
    text = text.replace("—", "―")
    return normalize_quotes(text)


def transform_segment(text: str, remap: dict[str, str]) -> str:
    text = normalize_editor_segment(text)
    out: list[str] = []
    for ch in text:
        if ch in remap:
            out.append(remap[ch])
            continue
        if ord(ch) < 0x80:
            raise ValueError(f"ASCII cru não permitido no texto visível: {ch!r} U+{ord(ch):04X}")
        out.append(ch)
    return "".join(out)


def runtime_temp_payload_size(encoded: bytes) -> int:
    i = 0
    count = 0
    while i < len(encoded):
        b = encoded[i]
        if b > 0x7F:
            if i + 1 >= len(encoded):
                raise ValueError("sequência multibyte truncada")
            count += 2
            i += 2
        elif b == 0x62:
            if i + 1 >= len(encoded):
                raise ValueError("token b? truncado")
            count += 1
            i += 2
        else:
            count += 1
            i += 1
    return count


def encode_ptbr_line(text: str, remap: dict[str, str], max_payload: int = CONSERVATIVE_TEMP_PAYLOAD) -> tuple[bytes, dict]:
    pieces = text.split(CONTROL_TOKEN)
    transformed = [transform_segment(seg, remap) for seg in pieces]
    joined = "br".join(transformed)
    try:
        encoded = joined.encode("shift_jis", errors="strict")
    except UnicodeEncodeError as exc:
        bad = joined[exc.start:exc.end]
        raise ValueError(f"caractere não representável após remap: {bad!r}") from exc

    expected_br = len(pieces) - 1
    i = 0
    raw_br = 0
    while i < len(encoded):
        b = encoded[i]
        if b > 0x7F:
            if i + 1 >= len(encoded):
                raise ValueError("sequência multibyte truncada")
            i += 2
            continue
        if b == 0x62 and i + 1 < len(encoded) and encoded[i + 1] == 0x72:
            raw_br += 1
            i += 2
            continue
        raise ValueError(f"byte ASCII cru 0x{b:02X} detectado fora do controle br")

    if raw_br != expected_br:
        raise ValueError(f"contagem de br inesperada: {raw_br} != {expected_br}")

    temp_size = runtime_temp_payload_size(encoded)
    if temp_size > max_payload:
        raise ValueError(f"linha excede limite conservador do runtime: {temp_size}>{max_payload} bytes")
    return encoded, {
        "encoded_bytes": len(encoded),
        "runtime_temp_payload_bytes": temp_size,
        "br_controls": expected_br,
        "max_payload": max_payload,
        "transformed_preview": joined,
        "ascii_mode": "all-visible-ascii-via-2byte-sjis-donors; raw-ascii-only-br-control",
    }
