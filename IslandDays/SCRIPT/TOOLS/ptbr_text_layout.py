#!/usr/bin/env python3
"""Word-wrap PT-BR por largura real da BCFNT/BCLYT de Island Days."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bcfnt_text_metrics import build_metrics, measure_text, serializable_model
from ptbr_runtime_codec import CONTROL_TOKEN, normalize_editor_segment

DEFAULT_SAFETY_MARGIN = 8.0


def _split_oversized_word(word: str, max_width: float, model: dict) -> list[str]:
    chunks: list[str] = []
    cur = ""
    for ch in word:
        cand = cur + ch
        if cur and measure_text(cand, model) > max_width:
            chunks.append(cur)
            cur = ch
        else:
            cur = cand
        if measure_text(cur, model) > max_width:
            raise ValueError(f"glifo isolado excede largura do pane: {ch!r}")
    if cur:
        chunks.append(cur)
    return chunks


def _wrap_segment(segment: str, max_width: float, model: dict) -> list[str]:
    segment = re.sub(r"[ \t]+", " ", segment.strip())
    if not segment:
        return [""]
    words = segment.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        if not word:
            continue
        if measure_text(word, model) > max_width:
            parts = _split_oversized_word(word, max_width, model)
        else:
            parts = [word]
        for part_idx, part in enumerate(parts):
            cand = part if not current else current + " " + part
            if measure_text(cand, model) <= max_width:
                current = cand
            else:
                if current:
                    lines.append(current)
                current = part
            if len(parts) > 1 and part_idx < len(parts) - 1:
                lines.append(current)
                current = ""
    if current or not lines:
        lines.append(current)
    return lines


def wrap_text(text: str, model: dict, safety_margin: float = DEFAULT_SAFETY_MARGIN, max_lines: int | None = None) -> tuple[str, dict]:
    pane_width = float(model["dialog_pane"]["width"])
    safe_width = pane_width - safety_margin
    if safe_width <= 0:
        raise ValueError("margem de segurança maior que o pane")
    if max_lines is None:
        max_lines = int(model["derived_max_lines"])

    raw_segments = text.split(CONTROL_TOKEN)
    segments = [normalize_editor_segment(seg) for seg in raw_segments]
    lines: list[str] = []
    explicit_breaks = max(0, len(segments) - 1)
    auto_breaks = 0
    for seg in segments:
        wrapped = _wrap_segment(seg, safe_width, model)
        auto_breaks += max(0, len(wrapped) - 1)
        lines.extend(wrapped)

    if len(lines) > max_lines:
        raise ValueError(f"texto requer {len(lines)} linhas visuais; máximo do pane={max_lines}")
    widths = [measure_text(line, model) if line else 0.0 for line in lines]
    if any(w > safe_width + 1e-6 for w in widths):
        raise ValueError("word-wrap produziu linha acima da largura segura")
    wrapped_text = CONTROL_TOKEN.join(lines)
    return wrapped_text, {
        "pane_width": pane_width,
        "safety_margin": safety_margin,
        "safe_width": safe_width,
        "max_lines": max_lines,
        "visual_lines": len(lines),
        "line_widths": widths,
        "explicit_breaks": explicit_breaks,
        "auto_breaks": auto_breaks,
        "wrapped_text": wrapped_text,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--common-arc", type=Path, default=ROOT / "01_REFERENCE_ENGLISH_PATCH" / "translated_files" / "Layout" / "common.arc")
    ap.add_argument("--pane", default="TextBox_00")
    ap.add_argument("--safety-margin", type=float, default=DEFAULT_SAFETY_MARGIN)
    ap.add_argument("--json", dest="json_out", type=Path)
    args = ap.parse_args()
    try:
        model = build_metrics(args.common_arc, args.pane)
        wrapped, meta = wrap_text(args.text, model, args.safety_margin)
        payload = {"format": "islanddays-ptbr-wrap-report-v1", "layout": serializable_model(model), **meta}
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[PASS] {meta['visual_lines']}/{meta['max_lines']} linhas | largura segura={meta['safe_width']:.1f}px")
        for i, (line, width) in enumerate(zip(wrapped.split(CONTROL_TOKEN), meta["line_widths"]), 1):
            print(f"  {i}: {width:.1f}px | {line}")
        print(f"[OUT] {wrapped}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
