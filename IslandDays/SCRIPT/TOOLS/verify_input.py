#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pipeline_common import *
from darc_tool import parse_darc


def main() -> int:
    try:
        script_j = resolve_script_j()
        txts = sorted(script_j.rglob("*.txt"))
        content_txts = [p for p in txts if p.name.lower() != "namelist.txt"]
        if len(txts) != EXPECTED_SCRIPT_FILES:
            raise ValueError(f"quantidade de TXT inesperada: {len(txts)} (esperado {EXPECTED_SCRIPT_FILES})")
        if len(content_txts) != EXPECTED_XML_FILES:
            raise ValueError(f"scripts traduzíveis inesperados: {len(content_txts)} (esperado {EXPECTED_XML_FILES})")

        total_lines = translatable = 0
        eols: dict[str, int] = {}
        for p in content_txts:
            raw = p.read_bytes()
            text = raw.decode("cp932", errors="strict")
            lines = text.splitlines()
            total_lines += len(lines)
            e = detect_eol(raw)
            eols[e] = eols.get(e, 0) + 1
            for line in lines:
                kind, _ = classify_line(line)
                if kind == "text":
                    translatable += 1

        if total_lines != EXPECTED_LINES:
            raise ValueError(f"linhas inesperadas: {total_lines} (esperado {EXPECTED_LINES})")
        if translatable != EXPECTED_TRANSLATABLE:
            raise ValueError(f"linhas traduzíveis inesperadas: {translatable} (esperado {EXPECTED_TRANSLATABLE})")

        common = INPUT_ROMFS / "Layout" / "common.arc"
        if not common.is_file():
            raise ValueError("Layout/common.arc ausente; ele é necessário para fonte e métricas do diálogo")
        arc_hash = sha256_file(common)
        arc_data, _, entries = parse_darc(common)
        font_e = next((e for e in entries if not e.is_dir and e.path == "font/sample.bcfnt"), None)
        if font_e is None:
            raise ValueError("common.arc não contém font/sample.bcfnt")
        font = arc_data[font_e.data_offset:font_e.data_offset + font_e.size_or_end]
        font_hash = sha256_bytes(font)
        if font_hash != EXPECTED_FONT_SHA256:
            raise ValueError("font/sample.bcfnt não corresponde à revisão validada de Island Days")

        payload = {
            "format": "islanddays-dialogue-pipeline-input-v1",
            "script_j": str(script_j),
            "txt_files": len(txts),
            "translation_files": len(content_txts),
            "lines": total_lines,
            "translatable_lines": translatable,
            "eol": eols,
            "common_arc_size": common.stat().st_size,
            "common_arc_sha256": arc_hash,
            "known_original_common_arc": arc_hash == EXPECTED_COMMON_ARC_SHA256,
            "font_sha256": font_hash,
        }
        REPORT_ROOT.mkdir(parents=True, exist_ok=True)
        (REPORT_ROOT / "input_validation.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[PASS] script_j: {len(content_txts)} scripts + namelist.txt")
        print(f"[PASS] linhas: {total_lines} | traduzíveis: {translatable}")
        print(f"[PASS] CP932 estrito | EOL: {eols}")
        if arc_hash == EXPECTED_COMMON_ARC_SHA256:
            print("[PASS] common.arc: revisão original conhecida")
        else:
            print("[WARN] common.arc difere do hash original conhecido, mas a BCFNT é compatível")
        print(f"[PASS] font/sample.bcfnt: {font_hash}")
        print(f"[INFO] relatório: {REPORT_ROOT / 'input_validation.json'}")
        return 0
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
