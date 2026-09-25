#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pipeline_common import *
from darc_tool import parse_darc, validate as validate_darc
from inspect_bcfnt_cmap import parse_cmaps
from bcfnt_text_metrics import build_metrics
from ptbr_runtime_codec import CONSERVATIVE_TEMP_PAYLOAD, encode_ptbr_line, load_remap
from ptbr_text_layout import DEFAULT_SAFETY_MARGIN, wrap_text
from validate_translation import validate


def cmap_locations(data: bytes) -> dict[int, tuple[int, int]]:
    import re
    out = {}
    for m in re.finditer(b"CMAP", data):
        off = m.start()
        size = struct.unpack_from("<I", data, off + 4)[0]
        if size < 20 or off + size > len(data):
            continue
        begin, end, method, _ = struct.unpack_from("<HHHH", data, off + 8)
        pos = off + 20
        if method == 1:
            for i, cp in enumerate(range(begin, end + 1)):
                idx = struct.unpack_from("<H", data, pos + i * 2)[0]
                if idx != 0xFFFF:
                    out[cp] = (pos + i * 2, idx)
        elif method == 2:
            count = struct.unpack_from("<H", data, pos)[0]
            q = pos + 2
            for i in range(count):
                cp, idx = struct.unpack_from("<HH", data, q + i * 4)
                out[cp] = (q + i * 4 + 2, idx)
    return out


def patch_font(font: bytes, plan: dict) -> bytes:
    _, mapping = parse_cmaps(font)
    loc = cmap_locations(font)
    if sha256_bytes(font) != plan.get("font_sha256"):
        raise ValueError("font/sample.bcfnt não corresponde ao plano de remapeamento")
    out = bytearray(font)
    for item in plan["remap"]:
        donor = ord(item["donor_char"])
        target = ord(item["target_char"])
        if donor not in loc or donor not in mapping or target not in mapping:
            raise ValueError(f"CMAP ausente para {item['donor_char']} -> {item['target_char']}")
        pos, old = loc[donor]
        if old != mapping[donor]:
            raise ValueError("glyph doador divergiu do CMAP atual")
        target_idx = mapping[target]
        struct.pack_into("<H", out, pos, target_idx)
    return bytes(out)


def patch_common_arc(path: Path, plan: dict) -> bytes:
    arc, _, entries = parse_darc(path)
    e = next((x for x in entries if not x.is_dir and x.path == "font/sample.bcfnt"), None)
    if e is None:
        raise ValueError("font/sample.bcfnt ausente de common.arc")
    start, end = e.data_offset, e.data_offset + e.size_or_end
    patched_font = patch_font(arc[start:end], plan)
    out = bytearray(arc)
    out[start:end] = patched_font
    return bytes(out)


def rebuild_file(xp: Path, model: dict, remap: dict, require_complete: bool) -> tuple[bytes, dict]:
    top = ET.parse(xp).getroot()
    eol = newline_bytes(top.get("source_eol") or "CRLF")
    out = bytearray()
    translated = fallback = 0
    for el in top.findall("line"):
        kind = el.get("kind")
        if kind == "text":
            tr = el.findtext("translation") or ""
            if tr.strip():
                wrapped, _ = wrap_text(tr, model, DEFAULT_SAFETY_MARGIN)
                encoded, _ = encode_ptbr_line(wrapped, remap, CONSERVATIVE_TEMP_PAYLOAD)
                out += encoded
                translated += 1
            else:
                if require_complete:
                    raise ValueError(f"{xp}: tradução pendente na linha {el.get('n')}")
                src = el.findtext("source_jp") or ""
                out += src.encode("cp932", errors="strict")
                fallback += 1
        else:
            src = el.findtext("preserved_source") or ""
            out += src.encode("cp932", errors="strict")
        out += eol
    return bytes(out), {"translated": translated, "fallback": fallback}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--require-complete", action="store_true")
    args = ap.parse_args()
    try:
        result = validate(args.require_complete)
        if result["status"] != "pass":
            for err in result["errors"][:50]:
                print("[FAIL]", err)
            raise ValueError("validação recusou o projeto")

        script_j = resolve_script_j()
        common = INPUT_ROMFS / "Layout" / "common.arc"
        plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
        remap = load_remap(PLAN_PATH)
        model = build_metrics(common)

        if OUTPUT_ROOT.exists():
            shutil.rmtree(OUTPUT_ROOT)
        romfs_out = OUTPUT_ROOT / "romfs"
        (romfs_out / "Script" / "script_j").mkdir(parents=True, exist_ok=True)
        (romfs_out / "Layout").mkdir(parents=True, exist_ok=True)

        patched_common = patch_common_arc(common, plan)
        out_common = romfs_out / "Layout" / "common.arc"
        out_common.write_bytes(patched_common)
        errs = validate_darc(out_common)
        if errs:
            raise ValueError("common.arc reconstruído inválido: " + "; ".join(errs))

        rows = []
        total_tr = total_fb = 0
        for xp in sorted(XML_ROOT.rglob("*.xml")):
            top = ET.parse(xp).getroot()
            rel = Path(top.get("path") or "")
            data, stats = rebuild_file(xp, model, remap, args.require_complete)
            dst = romfs_out / "Script" / "script_j" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            total_tr += stats["translated"]
            total_fb += stats["fallback"]
            rows.append({"path": rel.as_posix(), "sha256": sha256_bytes(data), **stats})

        report = {
            "format": "islanddays-dialogue-build-v1",
            "scope": "Script/script_j dialogue + static choices only; no UI/runtime ExeFS patch",
            "complete": total_fb == 0,
            "translated_lines": total_tr,
            "fallback_jp_lines": total_fb,
            "script_files": len(rows),
            "common_arc_original_sha256": sha256_file(common),
            "common_arc_output_sha256": sha256_bytes(patched_common),
            "font_remaps": len(plan["remap"]),
            "title_id": TITLE_ID,
            "files": rows,
        }
        (OUTPUT_ROOT / "BUILD_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[PASS] Overlay gerado: {romfs_out}")
        print(f"[PASS] scripts={len(rows)} | traduzidas={total_tr} | fallback JP={total_fb}")
        print(f"[PASS] common.arc local: {len(plan['remap'])} remaps de fonte; nenhum asset de UI traduzido")
        print("[INFO] Para Luma3DS: copie OUTPUT\romfs para luma\titles\0004000000120800\romfs")
        return 0
    except (OSError, UnicodeDecodeError, ValueError, ET.ParseError, json.JSONDecodeError, struct.error) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
