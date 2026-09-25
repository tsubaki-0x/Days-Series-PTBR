#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pipeline_common import *


def main() -> int:
    try:
        script_j = resolve_script_j()
        files = sorted(p for p in script_j.rglob("*.txt") if p.name.lower() != "namelist.txt")
        if XML_ROOT.exists():
            shutil.rmtree(XML_ROOT)
        XML_ROOT.mkdir(parents=True, exist_ok=True)
        file_rows = []
        total = text_count = 0
        for src in files:
            rel = src.relative_to(script_j)
            raw = src.read_bytes()
            decoded = raw.decode("cp932", errors="strict")
            lines = decoded.splitlines()
            eol = detect_eol(raw)
            top = ET.Element(
                "islanddays_translation_file",
                schema="islanddays-dialogue-pipeline-v1",
                path=rel.as_posix(),
                source_encoding="cp932",
                source_eol=eol,
                source_sha256=sha256_bytes(raw),
            )
            for n, line in enumerate(lines, 1):
                kind, locked = classify_line(line)
                el = ET.SubElement(top, "line", n=str(n), kind=kind, locked="true" if locked else "false")
                if kind == "text":
                    ET.SubElement(el, "source_jp").text = line
                    ET.SubElement(el, "translation")
                    text_count += 1
                else:
                    ET.SubElement(el, "preserved_source").text = line
                total += 1
            tree = ET.ElementTree(top)
            ET.indent(tree, space="  ")
            dst = XML_ROOT / rel.with_suffix(".xml")
            dst.parent.mkdir(parents=True, exist_ok=True)
            tree.write(dst, encoding="utf-8", xml_declaration=True)
            file_rows.append({"path": rel.as_posix(), "lines": len(lines), "sha256": sha256_bytes(raw), "eol": eol})

        payload = {
            "format": "islanddays-dialogue-extraction-v1",
            "files": len(files),
            "lines": total,
            "translatable_lines": text_count,
            "xml_root": str(XML_ROOT),
            "items": file_rows,
        }
        REPORT_ROOT.mkdir(parents=True, exist_ok=True)
        (REPORT_ROOT / "extraction_report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[PASS] {len(files)} XMLs gerados em: {XML_ROOT}")
        print(f"[PASS] {total} linhas preservadas | {text_count} campos <translation>")
        print("[NEXT] Edite SOMENTE o conteúdo de <translation>...</translation>.")
        return 0
    except (OSError, UnicodeDecodeError, ValueError, ET.ParseError) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
