#!/usr/bin/env python3
"""Partial, evidence-driven disassembler for the Summer Days rUGP VM.

This stage deliberately decodes only structures and instruction patterns that
can be validated against the analysed rUGP.rio build:

* post-pool import, export and label tables;
* 0x9F 00 <import-index> call anchors;
* 0x14 compact string-pool operands;
* 0x10 unsigned LEB128 integers inside the repeated message-assignment macro;
* the exact message-assignment macro used by all 14 verified dialogue samples.

Unknown VM bytes remain opaque.  This tool does not rebuild or modify scripts.
"""

from __future__ import annotations

import argparse
import bisect
import json
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from summer_days_rsx_tool import (
    FormatError,
    PoolEntry,
    ScriptLayout,
    decode_compact_operand,
    has_japanese,
    input_metadata,
    load_main,
    looks_like_path,
    sha256_bytes,
    write_json,
)


IMPORT_MARKER = b"\xff\xff\x00\x00\x0c\x00CStringArray"
IMPORT_CLASS_NAME = b"CStringArray"
EXPORT_CLASS_NAME = b"CExportEntryArray"
MESSAGE_ASSIGN_PREFIX = b"\x50\x45\xb5\x54\x14"
MESSAGE_ASSIGN_MIDDLE = b"\x34\x10"
MESSAGE_ASSIGN_END = 0xB0
FOCUS_IMPORTS = {
    "SsVoice",
    "SsMsg",
    "MsgP",
    "ExportLabelJump",
    "AddSelecter",
    "AddSelecterEx",
    "OnSelect",
    "OnSelectEx",
    "OnSelectMw",
}


def pos(value: int) -> dict[str, Any]:
    return {"decimal": value, "hex": f"0x{value:X}"}


def u16le(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise FormatError(f"uint16 fora do arquivo em 0x{offset:X}")
    return struct.unpack_from("<H", data, offset)[0]


def u32le(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise FormatError(f"uint32 fora do arquivo em 0x{offset:X}")
    return struct.unpack_from("<I", data, offset)[0]


def read_u8_string(data: bytes, cursor: int, encoding: str = "ascii") -> tuple[str, int, int]:
    if cursor >= len(data):
        raise FormatError("string com tamanho uint8 fora do arquivo")
    length_at = cursor
    length = data[cursor]
    cursor += 1
    end = cursor + length
    if end > len(data):
        raise FormatError(f"string truncada em 0x{length_at:X}")
    try:
        value = data[cursor:end].decode(encoding, errors="strict")
    except UnicodeDecodeError as exc:
        raise FormatError(f"string {encoding} invalida em 0x{cursor:X}: {exc}") from exc
    return value, end, length_at


def parse_symbol_tables(data: bytes, layout: ScriptLayout) -> dict[str, Any]:
    """Parse the serialized symbol tables immediately following main's pool."""

    search_end = min(len(data), layout.pool_end + 0x20000)
    marker_at = data.find(IMPORT_MARKER, layout.pool_end, search_end)
    if marker_at < 0:
        raise FormatError("CStringArray de imports nao encontrado apos o pool")

    import_class_offset = marker_at + len(IMPORT_MARKER) - len(IMPORT_CLASS_NAME)
    import_count_offset = import_class_offset + len(IMPORT_CLASS_NAME)
    import_count = u16le(data, import_count_offset)
    cursor = import_count_offset + 2
    imports: list[dict[str, Any]] = []
    for index in range(import_count):
        name, cursor, length_at = read_u8_string(data, cursor)
        imports.append(
            {
                "index": index,
                "name": name,
                "length_field": pos(length_at),
                "name_offset": pos(length_at + 1),
            }
        )

    export_class_offset = data.find(EXPORT_CLASS_NAME, cursor, min(search_end, cursor + 0x1000))
    if export_class_offset < 0:
        raise FormatError("CExportEntryArray nao encontrado depois dos imports")
    export_count_offset = export_class_offset + len(EXPORT_CLASS_NAME)
    export_count = u16le(data, export_count_offset)
    cursor = export_count_offset + 2
    exports: list[dict[str, Any]] = []
    for index in range(export_count):
        name, cursor, length_at = read_u8_string(data, cursor)
        relative_at = cursor
        relative = u32le(data, cursor)
        cursor += 4
        exports.append(
            {
                "index": index,
                "name": name,
                "length_field": pos(length_at),
                "name_offset": pos(length_at + 1),
                "relative_code_offset_field": pos(relative_at),
                "relative_code_offset": pos(relative),
                "absolute_code_offset": pos(layout.code_start + relative),
            }
        )

    label_table_start = cursor
    label_class_reference = u16le(data, cursor)
    cursor += 2
    label_count_offset = cursor
    label_count = u16le(data, cursor)
    cursor += 2
    labels: list[dict[str, Any]] = []
    for index in range(label_count):
        name, cursor, length_at = read_u8_string(data, cursor)
        relative_at = cursor
        relative = u32le(data, cursor)
        cursor += 4
        if relative >= layout.code_size:
            raise FormatError(
                f"label {name!r} aponta fora do codigo: 0x{relative:X}"
            )
        labels.append(
            {
                "index": index,
                "name": name,
                "length_field": pos(length_at),
                "name_offset": pos(length_at + 1),
                "relative_code_offset_field": pos(relative_at),
                "relative_code_offset": pos(relative),
                "absolute_code_offset": pos(layout.code_start + relative),
            }
        )

    final_zero_offset = cursor
    final_zero = u16le(data, cursor)
    cursor += 2
    if final_zero != 0:
        raise FormatError(
            f"terminador da tabela de labels nao e zero em 0x{final_zero_offset:X}"
        )

    return {
        "imports": imports,
        "exports": exports,
        "labels": labels,
        "layout": {
            "import_class_offset": pos(import_class_offset),
            "import_count_offset": pos(import_count_offset),
            "export_class_offset": pos(export_class_offset),
            "export_count_offset": pos(export_count_offset),
            "label_table_start": pos(label_table_start),
            "label_class_reference": f"0x{label_class_reference:04X}",
            "label_count_offset": pos(label_count_offset),
            "label_table_end": pos(final_zero_offset),
            "payload_end_exclusive": pos(cursor),
        },
    }


def decode_uleb128(data: bytes, offset: int, max_bytes: int = 5) -> tuple[int, int, bytes]:
    value = 0
    shift = 0
    cursor = offset
    while cursor < len(data) and cursor - offset < max_bytes:
        byte = data[cursor]
        value |= (byte & 0x7F) << shift
        cursor += 1
        if not byte & 0x80:
            return value, cursor - offset, data[offset:cursor]
        shift += 7
    raise FormatError(f"ULEB128 truncado/invalido em +0x{offset:X}")


def scan_message_assignments(
    code: bytes,
    layout: ScriptLayout,
    by_relative: dict[int, PoolEntry],
) -> list[dict[str, Any]]:
    """Decode only the repeated assignment macro proven by the 14 samples."""

    assignments: list[dict[str, Any]] = []
    cursor = 0
    while True:
        start = code.find(MESSAGE_ASSIGN_PREFIX, cursor)
        if start < 0:
            break
        cursor = start + 1
        string_opcode = start + len(MESSAGE_ASSIGN_PREFIX) - 1
        try:
            string_offset, string_width, string_raw = decode_compact_operand(
                code, string_opcode
            )
        except FormatError:
            continue
        after_string = string_opcode + 1 + string_width
        if code[after_string : after_string + 2] != MESSAGE_ASSIGN_MIDDLE:
            continue
        try:
            slot, slot_width, slot_raw = decode_uleb128(code, after_string + 2)
        except FormatError:
            continue
        end = after_string + 2 + slot_width
        if end >= len(code) or code[end] != MESSAGE_ASSIGN_END:
            continue
        entry = by_relative.get(string_offset)
        if entry is None:
            continue
        assignments.append(
            {
                "sequence_offset": pos(layout.code_start + start),
                "string_opcode_offset": pos(layout.code_start + string_opcode),
                "sequence_size": end + 1 - start,
                "string_operand_width": string_width,
                "string_operand_hex": string_raw.hex(" "),
                "pool_index": entry.index,
                "pool_relative_offset": pos(entry.relative_offset),
                "slot": slot,
                "slot_operand_width": slot_width,
                "slot_operand_hex": slot_raw.hex(" "),
                "text": entry.text,
            }
        )
    return assignments


def scan_import_calls(
    code: bytes,
    layout: ScriptLayout,
    imports: list[dict[str, Any]],
    by_relative: dict[int, PoolEntry],
) -> list[dict[str, Any]]:
    """Find exact 9F 00 <one-byte import-index> anchors.

    As in the original structural report, this is a byte-pattern anchor and not
    yet proof that every match lies on an instruction boundary.
    """

    result: list[dict[str, Any]] = []
    valid_offsets = set(by_relative)
    for symbol in imports:
        index = symbol["index"]
        if index > 0xFF:
            continue
        pattern = bytes((0x9F, 0x00, index))
        cursor = 0
        offsets: list[dict[str, Any]] = []
        while True:
            found = code.find(pattern, cursor)
            if found < 0:
                break
            cursor = found + 1
            arguments: list[dict[str, Any]] = []
            window_start = max(0, found - 48)
            for candidate in range(window_start, found):
                if code[candidate] != 0x14:
                    continue
                try:
                    value, width, raw = decode_compact_operand(code, candidate)
                except FormatError:
                    continue
                if value not in valid_offsets:
                    continue
                entry = by_relative[value]
                arguments.append(
                    {
                        "opcode_offset": pos(layout.code_start + candidate),
                        "operand_width": width,
                        "operand_hex": raw.hex(" "),
                        "pool_index": entry.index,
                        "pool_relative_offset": value,
                        "text": entry.text,
                    }
                )
            offsets.append(
                {
                    "offset": pos(layout.code_start + found),
                    "preceding_string_candidates": arguments[-8:],
                }
            )
        if offsets:
            result.append(
                {
                    "import_index": index,
                    "name": symbol["name"],
                    "pattern_hex": pattern.hex(" "),
                    "candidate_call_count": len(offsets),
                    "focus_message_command": symbol["name"] in FOCUS_IMPORTS,
                    "candidate_calls": offsets,
                }
            )
    return result


SCENE_STEM_RE = re.compile(r"^[0-9][0-9A-Za-z]*-[0-9A-Za-z_]+$")


def discover_scene_markers(
    entries: list[PoolEntry], label_names: set[str]
) -> list[dict[str, Any]]:
    markers: list[dict[str, Any]] = []
    for entry in entries:
        normalized_path = entry.text.replace("\\", "/")
        basename = normalized_path.rsplit("/", 1)[-1]
        if not basename.lower().endswith(".xml"):
            continue
        stem = basename[:-4]
        if not SCENE_STEM_RE.fullmatch(stem):
            continue
        scene = stem.replace("-", "")
        markers.append(
            {
                "scene": scene,
                "xml_path": entry.text,
                "pool_index": entry.index,
                "pool_relative_offset": entry.relative_offset,
                "label_table_match": scene in label_names,
            }
        )
    markers.sort(key=lambda item: item["pool_relative_offset"])
    return markers


def assign_scene(relative_offset: int, markers: list[dict[str, Any]]) -> dict[str, Any] | None:
    marker_offsets = [item["pool_relative_offset"] for item in markers]
    index = bisect.bisect_left(marker_offsets, relative_offset)
    if index >= len(markers):
        return None
    return markers[index]


def text_candidate(entry: PoolEntry) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if not has_japanese(entry.text):
        reasons.append("no_japanese")
    if looks_like_path(entry.text):
        reasons.append("path_like")
    if not entry.text.strip():
        reasons.append("empty_or_whitespace")
    if "\x00" in entry.text:
        reasons.append("embedded_nul")
    return not reasons, reasons


def build_dialogues(
    assignments: list[dict[str, Any]],
    entries: list[PoolEntry],
    scene_markers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_index = {entry.index: entry for entry in entries}
    grouped: dict[int, list[dict[str, Any]]] = {}
    for assignment in assignments:
        grouped.setdefault(assignment["pool_index"], []).append(assignment)

    dialogues: list[dict[str, Any]] = []
    scene_ordinals: dict[str, int] = {}
    for pool_index in sorted(grouped):
        entry = by_index[pool_index]
        accepted, rejection_reasons = text_candidate(entry)
        if not accepted:
            continue
        marker = assign_scene(entry.relative_offset, scene_markers)
        scene = marker["scene"] if marker else None
        if scene:
            scene_ordinals[scene] = scene_ordinals.get(scene, 0) + 1
            identifier = f"{scene}_{scene_ordinals[scene]:05d}"
        else:
            identifier = f"UNMAPPED_{pool_index:05d}"
        refs = grouped[pool_index]
        dialogues.append(
            {
                "id": identifier,
                "status": "DIALOGUE_CANDIDATE",
                "scene": scene,
                "scene_basis": (
                    (
                        "next ordered scene-like XML marker; normalized basename also exists in label table"
                        if marker["label_table_match"]
                        else "next ordered scene-like XML marker; no matching label-table entry"
                    )
                    if marker is not None
                    else "unmapped"
                ),
                "scene_xml": marker["xml_path"] if marker else None,
                "pool_index": pool_index,
                "pool_relative_offset": pos(entry.relative_offset),
                "pool_absolute_offset": pos(entry.absolute_offset),
                "original_bytes_hex": entry.raw.hex(),
                "original": entry.text,
                "translation": None,
                "speaker": None,
                "voice": None,
                "has_internal_lf": "\n" in entry.text,
                "assignment_references": [
                    {
                        "sequence_offset": item["sequence_offset"],
                        "string_opcode_offset": item["string_opcode_offset"],
                        "slot": item["slot"],
                        "string_operand_width": item["string_operand_width"],
                    }
                    for item in refs
                ],
                "classification": {
                    "accepted_by": [
                        "verified message-assignment macro",
                        "contains Japanese characters",
                        "not path-like",
                    ],
                    "limitations": [
                        "speaker and voice are not yet linked",
                        "choice/UI text can still be mixed with dialogue",
                    ],
                    "rejection_reasons": rejection_reasons,
                },
            }
        )
    return dialogues


def expected_decimal(value: Any) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, dict) and isinstance(value.get("decimal"), int):
        return value["decimal"]
    raise FormatError(f"offset esperado invalido: {value!r}")


def validate_samples(
    samples_path: Path | None,
    assignments: list[dict[str, Any]],
    dialogues: list[dict[str, Any]],
) -> dict[str, Any] | None:
    if samples_path is None:
        return None
    samples = json.loads(samples_path.read_text(encoding="utf-8"))
    if not isinstance(samples, list):
        raise FormatError("amostras devem formar uma lista JSON")
    assignment_keys = {
        (
            item["pool_index"],
            item["pool_relative_offset"]["decimal"],
            item["string_opcode_offset"]["decimal"],
        )
        for item in assignments
    }
    dialogue_by_pool = {item["pool_index"]: item for item in dialogues}
    results = []
    for sample in samples:
        pool_index = int(sample["pool_entry_index"])
        relative = expected_decimal(sample["pool_relative_offset"])
        refs = (sample.get("possible_opcode") or {}).get("references") or []
        expected_code_offsets = [
            expected_decimal(item["opcode_offset"])
            for item in refs
            if "opcode_offset" in item
        ]
        assignment_match = any(
            (pool_index, relative, code_offset) in assignment_keys
            for code_offset in expected_code_offsets
        )
        dialogue = dialogue_by_pool.get(pool_index)
        expected_scene = (sample.get("possible_scene_id") or {}).get("value")
        scene_match = bool(dialogue) and dialogue["scene"] == expected_scene
        text_match = bool(dialogue) and dialogue["original"] == sample.get("text")
        status = "PASS" if assignment_match and scene_match and text_match else "FAIL"
        results.append(
            {
                "pool_index": pool_index,
                "expected_scene": expected_scene,
                "assignment_match": assignment_match,
                "scene_match": scene_match,
                "text_match": text_match,
                "status": status,
            }
        )
    return {
        "sample_count": len(results),
        "pass_count": sum(item["status"] == "PASS" for item in results),
        "fail_count": sum(item["status"] == "FAIL" for item in results),
        "all_pass": all(item["status"] == "PASS" for item in results),
        "samples": results,
    }


def build_documents(
    source: Path,
    data: bytes,
    layout: ScriptLayout,
    entries: list[PoolEntry],
    samples_path: Path | None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None]:
    symbols = parse_symbol_tables(data, layout)
    by_relative = {entry.relative_offset: entry for entry in entries}
    code = data[layout.code_start : layout.code_end]
    assignments = scan_message_assignments(code, layout, by_relative)
    calls = scan_import_calls(code, layout, symbols["imports"], by_relative)
    label_names = {item["name"] for item in symbols["labels"]}
    scene_markers = discover_scene_markers(entries, label_names)
    dialogues = build_dialogues(assignments, entries, scene_markers)
    validation = validate_samples(samples_path, assignments, dialogues)

    focus_calls = [item for item in calls if item["focus_message_command"]]
    trace = {
        "format": "Summer Days partial VM disassembly trace",
        "schema_version": 2,
        "mode": "read-only partial disassembly",
        "source": input_metadata(source, data),
        "selected_script": layout.as_dict(),
        "decoded_subset": {
            "string_operand": "0x14 + compact uint16/two-word pool offset",
            "integer_operand": "0x10 + unsigned LEB128 inside verified macro",
            "import_call_anchor": "9F 00 + one-byte import index",
            "message_assignment_macro": MESSAGE_ASSIGN_PREFIX.hex(" ")
            + " <str> 34 10 <slot:uleb128> b0",
        },
        "unknown_semantics": [
            "complete instruction-length table",
            "0x9D and 0x97 call/jump semantics",
            "speaker and voice relationship for each message",
            "choice/UI separation",
            "relocation and rebuild rules",
        ],
        "symbol_tables": symbols,
        "scene_markers": scene_markers,
        "import_call_anchors": calls,
        "message_assignments": assignments,
        "summary": {
            "import_count": len(symbols["imports"]),
            "export_count": len(symbols["exports"]),
            "label_count": len(symbols["labels"]),
            "scene_marker_count": len(scene_markers),
            "scene_markers_with_label_match": sum(
                item["label_table_match"] for item in scene_markers
            ),
            "imports_with_call_candidates": len(calls),
            "focus_call_candidate_count": sum(
                item["candidate_call_count"] for item in focus_calls
            ),
            "message_assignment_count": len(assignments),
            "distinct_assigned_pool_entries": len(
                {item["pool_index"] for item in assignments}
            ),
            "dialogue_candidate_count": len(dialogues),
        },
    }

    dialogue_doc = {
        "format": "Summer Days main.rsx dialogue candidates",
        "schema_version": 2,
        "source": input_metadata(source, data),
        "status": "candidate extraction; not yet safe for reinsertion",
        "selection": {
            "required": [
                "referenced by the verified message-assignment macro",
                "contains Japanese characters",
                "not path-like",
            ],
            "scene_mapping": (
                "next ordered scene-like XML marker; label-table match recorded separately"
            ),
            "known_limitations": [
                "may include choices or UI text",
                "speaker and voice fields remain null",
                "do not change string lengths in main.rsx yet",
            ],
        },
        "scene_count": len({item["scene"] for item in dialogues if item["scene"]}),
        "dialogue_candidate_count": len(dialogues),
        "dialogues": dialogues,
    }
    return trace, dialogue_doc, validation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Disassembler parcial e extrator de candidatos de dialogo de Summer Days."
    )
    parser.add_argument("input", type=Path, help="rUGP.rio")
    parser.add_argument("--trace", type=Path, required=True, help="trace JSON completo")
    parser.add_argument(
        "--dialogues", type=Path, required=True, help="JSON de candidatos de dialogo"
    )
    parser.add_argument("--samples", type=Path, help="14 amostras para validacao")
    parser.add_argument("--validation", type=Path, help="relatorio das amostras")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.samples and not args.validation:
        print("ERRO: --validation e obrigatorio quando --samples e usado", file=sys.stderr)
        return 1
    try:
        data, _, layout, entries = load_main(args.input)
        trace, dialogues, validation = build_documents(
            args.input, data, layout, entries, args.samples
        )
        write_json(args.trace, trace)
        write_json(args.dialogues, dialogues)
        if validation is not None and args.validation is not None:
            validation_doc = {
                "format": "Summer Days Stage 2 validation",
                "schema_version": 2,
                "source": input_metadata(args.input, data),
                "trace_sha256": sha256_bytes(args.trace.read_bytes()),
                "dialogues_sha256": sha256_bytes(args.dialogues.read_bytes()),
                **validation,
            }
            write_json(args.validation, validation_doc)
        print(json.dumps(trace["summary"], ensure_ascii=False, indent=2))
        if validation is not None:
            print(
                f"amostras: {validation['pass_count']}/{validation['sample_count']} PASS"
            )
            return 0 if validation["all_pass"] else 2
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, FormatError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
