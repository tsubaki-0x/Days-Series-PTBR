#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pipeline_common import *
from bcfnt_text_metrics import build_metrics
from ptbr_runtime_codec import CONSERVATIVE_TEMP_PAYLOAD, encode_ptbr_line, load_remap
from ptbr_text_layout import DEFAULT_SAFETY_MARGIN, wrap_text

SELECTION_RE = re.compile(r"●selection\s+(\d+)", re.I)
CHOICE_MAX_CHARS = 22


def load_source_map(script_j: Path) -> dict[str, list[str]]:
    out = {}
    for p in sorted(x for x in script_j.rglob("*.txt") if x.name.lower() != "namelist.txt"):
        out[p.relative_to(script_j).as_posix()] = p.read_bytes().decode("cp932", errors="strict").splitlines()
    return out


def validate(require_complete: bool = False) -> dict:
    script_j = resolve_script_j()
    common = INPUT_ROMFS / "Layout" / "common.arc"
    if not common.is_file():
        raise ValueError("Layout/common.arc ausente")
    model = build_metrics(common)
    remap = load_remap(PLAN_PATH)
    src_map = load_source_map(script_j)
    xmls = sorted(XML_ROOT.rglob("*.xml"))
    errors: list[str] = []
    warnings: list[str] = []
    translated = pending = 0
    choices = 0
    max_payload = 0
    max_visual_lines = 0

    if len(xmls) != EXPECTED_XML_FILES:
        errors.append(f"quantidade de XMLs: {len(xmls)} != {EXPECTED_XML_FILES}")

    seen_paths = set()
    for xp in xmls:
        try:
            top = ET.parse(xp).getroot()
        except ET.ParseError as exc:
            errors.append(f"{xp}: XML inválido: {exc}")
            continue
        if top.tag != "islanddays_translation_file" or top.get("schema") != "islanddays-dialogue-pipeline-v1":
            errors.append(f"{xp}: schema inválido")
            continue
        rel = top.get("path") or ""
        seen_paths.add(rel)
        source_lines = src_map.get(rel)
        if source_lines is None:
            errors.append(f"{xp}: caminho não existe no script_j original: {rel}")
            continue
        elems = list(top.findall("line"))
        if len(elems) != len(source_lines):
            errors.append(f"{rel}: linhas XML={len(elems)} original={len(source_lines)}")
            continue

        for idx, (el, original) in enumerate(zip(elems, source_lines), 1):
            if int(el.get("n") or "0") != idx:
                errors.append(f"{rel}:{idx}: numeração XML alterada")
                continue
            kind, _ = classify_line(original)
            if el.get("kind") != kind:
                errors.append(f"{rel}:{idx}: kind alterado ({el.get('kind')} != {kind})")
                continue
            if kind == "text":
                jp = el.findtext("source_jp") or ""
                if jp != original:
                    errors.append(f"{rel}:{idx}: <source_jp> foi alterado")
                    continue
                tr = el.findtext("translation") or ""
                if not tr.strip():
                    pending += 1
                    continue
                translated += 1
                if "\r" in tr or "\n" in tr:
                    errors.append(f"{rel}:{idx}: use {{br}}; CR/LF literal não é permitido")
                    continue
                try:
                    wrapped, wm = wrap_text(tr, model, DEFAULT_SAFETY_MARGIN)
                    _, cm = encode_ptbr_line(wrapped, remap, CONSERVATIVE_TEMP_PAYLOAD)
                    max_payload = max(max_payload, cm["runtime_temp_payload_bytes"])
                    max_visual_lines = max(max_visual_lines, wm["visual_lines"])
                except ValueError as exc:
                    errors.append(f"{rel}:{idx}: {exc}")
            else:
                preserved = el.findtext("preserved_source") or ""
                if preserved != original:
                    errors.append(f"{rel}:{idx}: linha técnica/comentário foi alterada")

        for i, el in enumerate(elems):
            if el.get("kind") != "comment":
                continue
            marker = el.findtext("preserved_source") or ""
            m = SELECTION_RE.search(marker)
            if not m:
                continue
            expected = int(m.group(1))
            got = 0
            j = i + 1
            while j < len(elems) and got < expected:
                cand = elems[j]
                if cand.get("kind") == "text":
                    tr = cand.findtext("translation") or ""
                    if tr.strip():
                        if "{br}" in tr:
                            errors.append(f"{rel}:{cand.get('n')}: choice não deve usar {{br}}")
                        if len(tr) > CHOICE_MAX_CHARS:
                            errors.append(f"{rel}:{cand.get('n')}: choice {len(tr)}>{CHOICE_MAX_CHARS} caracteres: {tr}")
                    got += 1
                    choices += 1
                elif cand.get("kind") == "comment":
                    break
                j += 1
            if got != expected:
                errors.append(f"{rel}:{el.get('n')}: selection {expected} contém {got} opções")

    missing = set(src_map) - seen_paths
    extra = seen_paths - set(src_map)
    if missing:
        errors.append(f"XMLs ausentes para {len(missing)} script(s)")
    if extra:
        errors.append(f"XMLs sem fonte para {len(extra)} script(s)")
    if require_complete and pending:
        errors.append(f"tradução incompleta: {pending} campo(s) <translation> vazio(s)")

    return {
        "format": "islanddays-dialogue-validation-v1",
        "require_complete": require_complete,
        "xml_files": len(xmls),
        "translated": translated,
        "pending": pending,
        "choices_detected": choices,
        "choice_limit_chars": CHOICE_MAX_CHARS,
        "max_runtime_payload": max_payload,
        "max_visual_lines": max_visual_lines,
        "errors": errors,
        "warnings": warnings,
        "status": "pass" if not errors else "fail",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--require-complete", action="store_true")
    args = ap.parse_args()
    try:
        result = validate(args.require_complete)
    except (OSError, UnicodeDecodeError, ValueError, ET.ParseError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    name = "validation_final.json" if args.require_complete else "validation_partial.json"
    (REPORT_ROOT / name).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[INFO] XMLs={result['xml_files']} | traduzidas={result['translated']} | pendentes={result['pending']}")
    print(f"[INFO] choices estáticas detectadas={result['choices_detected']} | limite={CHOICE_MAX_CHARS} chars")
    print(f"[INFO] payload máximo={result['max_runtime_payload']}/136 | linhas visuais máx={result['max_visual_lines']}/3")
    for err in result["errors"][:100]:
        print("[FAIL]", err)
    if len(result["errors"]) > 100:
        print(f"[INFO] ... +{len(result['errors'])-100} erro(s)")
    if result["status"] == "pass":
        print("[PASS] Tradução válida para reconstrução.")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
