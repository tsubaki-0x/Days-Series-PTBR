#!/usr/bin/env python3
"""Inspeciona blocos CMAP de uma BCFNT e audita os glifos necessários ao PT-BR."""
from __future__ import annotations

import argparse
import json
import re
import struct
from pathlib import Path

PTBR_REQUIRED = (
    "áàâãäÁÀÂÃÄçÇéèêëÉÈÊËíìîïÍÌÎÏóòôõöÓÒÔÕÖúùûüÚÙÛÜ"
)


def parse_cmaps(data: bytes) -> tuple[list[dict], dict[int, int]]:
    sections: list[dict] = []
    mapping: dict[int, int] = {}
    for m in re.finditer(b"CMAP", data):
        off = m.start()
        if off + 20 > len(data):
            continue
        size = struct.unpack_from("<I", data, off + 4)[0]
        if size < 20 or off + size > len(data):
            continue
        begin, end, method, reserved = struct.unpack_from("<HHHH", data, off + 8)
        next_offset = struct.unpack_from("<I", data, off + 16)[0]
        pos = off + 20
        local: dict[int, int] = {}
        if method == 0:
            if pos + 2 > off + size:
                continue
            first = struct.unpack_from("<H", data, pos)[0]
            for cp in range(begin, end + 1):
                local[cp] = first + (cp - begin)
        elif method == 1:
            count = end - begin + 1
            if pos + count * 2 > off + size:
                continue
            vals = struct.unpack_from("<" + "H" * count, data, pos)
            for cp, idx in zip(range(begin, end + 1), vals):
                if idx != 0xFFFF:
                    local[cp] = idx
        elif method == 2:
            if pos + 2 > off + size:
                continue
            count = struct.unpack_from("<H", data, pos)[0]
            pos += 2
            if pos + count * 4 > off + size:
                continue
            for _ in range(count):
                cp, idx = struct.unpack_from("<HH", data, pos)
                pos += 4
                local[cp] = idx
        else:
            continue
        mapping.update(local)
        sections.append({
            "offset": off,
            "size": size,
            "code_begin": begin,
            "code_end": end,
            "method": method,
            "next_offset": next_offset,
            "mapping_count": len(local),
        })
    if not sections:
        raise ValueError("nenhum CMAP BCFNT reconhecido")
    return sections, mapping


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("font", type=Path)
    ap.add_argument("--json", dest="json_out", type=Path)
    args = ap.parse_args()
    try:
        data = args.font.read_bytes()
        if data[:4] != b"CFNT":
            raise ValueError("arquivo não começa com CFNT")
        sections, mapping = parse_cmaps(data)
        chars = []
        missing = []
        for ch in PTBR_REQUIRED:
            cp = ord(ch)
            entry = {"char": ch, "codepoint": f"U+{cp:04X}", "glyph_index": mapping.get(cp)}
            chars.append(entry)
            if cp not in mapping:
                missing.append(ch)
        payload = {
            "font": str(args.font),
            "size": len(data),
            "cmap_sections": sections,
            "mapped_codepoints": len(mapping),
            "ptbr_required": chars,
            "ptbr_missing": missing,
            "ptbr_complete": not missing,
        }
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[PASS] Relatório salvo: {args.json_out}")
        print(f"[INFO] CMAPs: {len(sections)} | codepoints mapeados: {len(mapping)}")
        if missing:
            print(f"[FAIL] Glifos PT-BR ausentes: {''.join(missing)}")
            return 1
        print("[PASS] Todos os caracteres acentuados PT-BR auditados possuem entrada CMAP na BCFNT.")
        return 0
    except (OSError, ValueError, struct.error) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
