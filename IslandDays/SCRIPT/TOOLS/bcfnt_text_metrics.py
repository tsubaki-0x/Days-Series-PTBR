#!/usr/bin/env python3
"""Lê métricas CWDH de uma BCFNT e panes txt1 de um BCLYT.

O objetivo principal é fornecer medidas reproduzíveis para o word-wrap do
script_j de Island Days. O parser é deliberadamente pequeno e cobre apenas as
estruturas observadas no sample.bcfnt/dialog_text.bclyt do jogo.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from darc_tool import parse_darc
from inspect_bcfnt_cmap import parse_cmaps


def load_common_resources(common_arc: Path) -> tuple[bytes, bytes]:
    data, _, entries = parse_darc(common_arc)
    by_path = {e.path: e for e in entries if not e.is_dir}
    needed = ["font/sample.bcfnt", "blyt/dialog_text.bclyt"]
    missing = [p for p in needed if p not in by_path]
    if missing:
        raise ValueError("recursos ausentes em common.arc: " + ", ".join(missing))
    out = []
    for path in needed:
        e = by_path[path]
        out.append(data[e.data_offset:e.data_offset + e.size_or_end])
    return out[0], out[1]


def parse_finf(font: bytes) -> dict:
    off = font.find(b"FINF")
    if off < 0 or off + 0x20 > len(font):
        raise ValueError("FINF ausente/incompleto")
    size = struct.unpack_from("<I", font, off + 4)[0]
    if size < 0x20 or off + size > len(font):
        raise ValueError("FINF inválido")
    return {
        "offset": off,
        "size": size,
        "font_type": font[off + 8],
        "line_feed": font[off + 9],
        "default_left": struct.unpack_from("<b", font, off + 12)[0],
        "default_glyph_width": font[off + 13],
        "default_char_width": font[off + 14],
        "encoding": font[off + 15],
        "height": font[off + 28],
        "width": font[off + 29],
        "ascent": font[off + 30],
    }


def parse_cwdh(font: bytes) -> tuple[list[dict], dict[int, dict]]:
    sections: list[dict] = []
    metrics: dict[int, dict] = {}
    for m in re.finditer(b"CWDH", font):
        off = m.start()
        if off + 16 > len(font):
            continue
        size = struct.unpack_from("<I", font, off + 4)[0]
        if size < 16 or off + size > len(font):
            continue
        start, end = struct.unpack_from("<HH", font, off + 8)
        nxt = struct.unpack_from("<I", font, off + 12)[0]
        count = end - start + 1
        if count < 0 or off + 16 + count * 3 > off + size:
            continue
        pos = off + 16
        for glyph_index in range(start, end + 1):
            left = struct.unpack_from("<b", font, pos)[0]
            glyph_width = font[pos + 1]
            char_width = font[pos + 2]
            metrics[glyph_index] = {
                "left": left,
                "glyph_width": glyph_width,
                "char_width": char_width,
            }
            pos += 3
        sections.append({
            "offset": off,
            "size": size,
            "start_index": start,
            "end_index": end,
            "count": count,
            "next_offset": nxt,
        })
    if not sections:
        raise ValueError("nenhum CWDH reconhecido")
    return sections, metrics


def parse_bclyt_text_panes(layout: bytes) -> list[dict]:
    if layout[:4] != b"CLYT":
        raise ValueError("BCLYT não começa com CLYT")
    panes = []
    for m in re.finditer(b"txt1", layout):
        off = m.start()
        if off + 0x6C > len(layout):
            continue
        size = struct.unpack_from("<I", layout, off + 4)[0]
        if size < 0x6C or off + size > len(layout):
            continue
        raw_name = layout[off + 0x0C:off + 0x1C]
        name = raw_name.split(b"\0", 1)[0].decode("ascii", errors="replace")
        width, height = struct.unpack_from("<ff", layout, off + 0x44)
        font_w, font_h = struct.unpack_from("<ff", layout, off + 0x64)
        if not all(math.isfinite(x) for x in (width, height, font_w, font_h)):
            continue
        panes.append({
            "offset": off,
            "size": size,
            "name": name,
            "width": width,
            "height": height,
            "font_size_x": font_w,
            "font_size_y": font_h,
        })
    if not panes:
        raise ValueError("nenhum pane txt1 reconhecido")
    return panes


def build_metrics(common_arc: Path, pane_name: str = "TextBox_00") -> dict:
    font, layout = load_common_resources(common_arc)
    finf = parse_finf(font)
    cwdh_sections, glyph_metrics = parse_cwdh(font)
    _, cmap = parse_cmaps(font)
    panes = parse_bclyt_text_panes(layout)
    pane = next((p for p in panes if p["name"] == pane_name), None)
    if pane is None:
        raise ValueError(f"pane {pane_name!r} não encontrado")
    nominal_w = finf["width"] or 1
    nominal_h = finf["height"] or 1
    scale_x = pane["font_size_x"] / nominal_w
    scale_y = pane["font_size_y"] / nominal_h
    max_lines = max(1, int(math.floor(pane["height"] / pane["font_size_y"] + 1e-6)))
    try:
        common_label = common_arc.resolve().relative_to(ROOT.resolve()).as_posix()
    except Exception:
        common_label = str(common_arc)
    return {
        "format": "islanddays-dialog-metrics-v1",
        "common_arc": common_label,
        "font": {
            "finf": finf,
            "cwdh_sections": cwdh_sections,
            "mapped_codepoints": len(cmap),
            "glyph_metric_count": len(glyph_metrics),
        },
        "dialog_pane": pane,
        "scale_x": scale_x,
        "scale_y": scale_y,
        "derived_max_lines": max_lines,
        "_cmap": cmap,
        "_glyph_metrics": glyph_metrics,
    }


def measure_text(text: str, model: dict) -> float:
    cmap = model["_cmap"]
    gm = model["_glyph_metrics"]
    scale = model["scale_x"]
    width = 0.0
    for ch in text:
        cp = ord(ch)
        glyph = cmap.get(cp)
        if glyph is None:
            raise ValueError(f"codepoint sem CMAP: {ch!r} U+{cp:04X}")
        meta = gm.get(glyph)
        if meta is None:
            raise ValueError(f"glyph {glyph} sem CWDH para {ch!r}")
        width += meta["char_width"] * scale
    return width


def serializable_model(model: dict) -> dict:
    return {k: v for k, v in model.items() if not k.startswith("_")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--common-arc", type=Path, default=ROOT / "01_REFERENCE_ENGLISH_PATCH" / "translated_files" / "Layout" / "common.arc")
    ap.add_argument("--pane", default="TextBox_00")
    ap.add_argument("--text")
    ap.add_argument("--json", dest="json_out", type=Path)
    args = ap.parse_args()
    try:
        model = build_metrics(args.common_arc, args.pane)
        payload = serializable_model(model)
        if args.text is not None:
            payload["sample_text"] = args.text
            payload["sample_width"] = measure_text(args.text, model)
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[PASS] Relatório salvo: {args.json_out}")
        pane = model["dialog_pane"]
        print(f"[PASS] BCFNT: CWDH={model['font']['glyph_metric_count']} glyphs | CMAP={model['font']['mapped_codepoints']} codepoints")
        print(f"[PASS] BCLYT {pane['name']}: {pane['width']:.1f}x{pane['height']:.1f} | fonte {pane['font_size_x']:.1f}x{pane['font_size_y']:.1f} | linhas={model['derived_max_lines']}")
        if args.text is not None:
            print(f"[INFO] largura: {payload['sample_width']:.1f}/{pane['width']:.1f}")
        return 0
    except (OSError, ValueError, struct.error) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
