#!/usr/bin/env python3
"""Stage 3 partial semantic disassembler for Summer Days ``main.rsx``.

Stage 2 proved the text-assignment macro. This stage adds two independently
verified views: Japanese text assignments grouped by the next scene XML anchor
and voiced runtime events grouped by the scene encoded in their voice path.

Recognised runtime shape::

    10 <n0> 10 <n1> 10 <n2> 10 <n3>
    45 14 <voice> 14 <character-slot> 14 <lip-pattern> (97|9D) <opaque>

The numeric operands and tail remain semantically opaque. In particular, n0 is
not treated as a text slot: corpus-wide evidence disproves that interpretation.
No line-level text/voice or speaker identity is claimed by this stage.
"""

from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
from collections import defaultdict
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
from summer_days_vm_disasm import (
    decode_uleb128,
    discover_scene_markers,
    parse_symbol_tables,
    pos,
    scan_import_calls,
    scan_message_assignments,
)


VOICE_PATH_RE = re.compile(r"(?:^|/)VA[^/]*/[^/]+\.ogg$", re.IGNORECASE)
CHARACTER_SLOT_RE = re.compile(r"^chr\d+$", re.IGNORECASE)


def parse_10_uleb(code: bytes, cursor: int) -> tuple[int, int, bytes]:
    if cursor >= len(code) or code[cursor] != 0x10:
        raise FormatError(f"esperado opcode 0x10 em +0x{cursor:X}")
    value, width, raw = decode_uleb128(code, cursor + 1)
    return value, cursor + 1 + width, raw


def parse_14_string(
    code: bytes, cursor: int, by_relative: dict[int, PoolEntry]
) -> tuple[PoolEntry, int, int, bytes]:
    if cursor >= len(code) or code[cursor] != 0x14:
        raise FormatError(f"esperado opcode 0x14 em +0x{cursor:X}")
    value, width, raw = decode_compact_operand(code, cursor)
    entry = by_relative.get(value)
    if entry is None:
        raise FormatError(f"0x14 nao resolve para o pool em +0x{cursor:X}")
    return entry, cursor + 1 + width, width, raw


def scene_from_voice_path(path: str) -> str | None:
    """Return the scene encoded by known ``DATA/.../*.ogg`` layouts."""
    parts = [part for part in path.replace("\\", "/").split("/") if part]
    try:
        data_index = next(i for i, part in enumerate(parts) if part.upper() == "DATA")
    except StopIteration:
        return None
    tail = parts[data_index + 1 :]
    if len(tail) < 3 or tail[0].lower().startswith("summerdayssound"):
        return None
    if len(tail) >= 4 and tail[2].upper().startswith("VA"):
        return (tail[0] + tail[1]).replace("-", "").upper()
    if tail[1].upper().startswith("VA"):
        # DATA/04SK/VA00/000.ogg corresponds to XML scene 04SK-A00.
        return (tail[0] + tail[1][1:]).replace("-", "").upper()
    return None


def voice_metadata(path: str) -> dict[str, Any]:
    normalized = path.replace("\\", "/")
    parts = normalized.split("/")
    return {
        "path": path,
        "file_name": parts[-1] if parts else normalized,
        "voice_group": parts[-2] if len(parts) >= 2 else None,
        "scene_from_path": scene_from_voice_path(path),
    }


def scan_runtime_message_records(
    code: bytes,
    layout: ScriptLayout,
    by_relative: dict[int, PoolEntry],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for start, opcode in enumerate(code):
        if opcode != 0x10:
            continue
        cursor = start
        numbers: list[dict[str, Any]] = []
        try:
            for ordinal in range(4):
                value, cursor, raw = parse_10_uleb(code, cursor)
                numbers.append(
                    {
                        "name": f"parameter_{ordinal}",
                        "value": value,
                        "operand_hex": raw.hex(" "),
                        "semantic_status": "opaque",
                    }
                )
            if cursor >= len(code) or code[cursor] != 0x45:
                continue
            opcode_45 = cursor
            cursor += 1
            strings: list[dict[str, Any]] = []
            for role in ("voice", "character_slot", "lip_pattern"):
                opcode_at = cursor
                entry, cursor, width, raw = parse_14_string(code, cursor, by_relative)
                strings.append(
                    {
                        "role": role,
                        "opcode_offset": pos(layout.code_start + opcode_at),
                        "pool_index": entry.index,
                        "pool_relative_offset": pos(entry.relative_offset),
                        "operand_width": width,
                        "operand_hex": raw.hex(" "),
                        "text": entry.text,
                    }
                )
            if cursor >= len(code) or code[cursor] not in (0x97, 0x9D):
                continue
        except FormatError:
            continue

        voice_entry = by_relative[strings[0]["pool_relative_offset"]["decimal"]]
        character_entry = by_relative[strings[1]["pool_relative_offset"]["decimal"]]
        lip_entry = by_relative[strings[2]["pool_relative_offset"]["decimal"]]
        if not VOICE_PATH_RE.search(voice_entry.text.replace("\\", "/")):
            continue
        if not CHARACTER_SLOT_RE.fullmatch(character_entry.text):
            continue

        records.append(
            {
                "runtime_sequence_offset": pos(layout.code_start + start),
                "opcode_45_offset": pos(layout.code_start + opcode_45),
                "tail_call_opcode": f"0x{code[cursor]:02X}",
                "tail_call_opcode_offset": pos(layout.code_start + cursor),
                "tail_call_operand_status": "opaque",
                "tail_call_following_bytes_hex": code[
                    cursor + 1 : min(len(code), cursor + 5)
                ].hex(" "),
                "numeric_parameters": numbers,
                "numeric_parameter_semantics": "unresolved",
                "voice": voice_metadata(voice_entry.text),
                "character_slot": character_entry.text,
                "character_slot_pool_index": character_entry.index,
                "character_identity": None,
                "lip_pattern": lip_entry.text,
                "lip_pattern_pool_index": lip_entry.index,
                "string_operands": strings,
                "text_link": None,
                "text_link_status": "unresolved; no numeric parameter is a proven text slot",
            }
        )
    return records


def assignment_scene(
    assignment: dict[str, Any], anchors: list[dict[str, Any]]
) -> str | None:
    offsets = [item["code_offset"]["decimal"] for item in anchors]
    code_offset = assignment["sequence_offset"]["decimal"]
    index = bisect.bisect_left(offsets, code_offset)
    return None if index >= len(anchors) else anchors[index]["scene"]


def discover_scene_code_anchors(
    code: bytes,
    layout: ScriptLayout,
    by_relative: dict[int, PoolEntry],
    markers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    marker_by_relative = {item["pool_relative_offset"]: item for item in markers}
    anchors: list[dict[str, Any]] = []
    for cursor, opcode in enumerate(code):
        if opcode != 0x14:
            continue
        try:
            value, width, raw = decode_compact_operand(code, cursor)
        except FormatError:
            continue
        marker = marker_by_relative.get(value)
        if marker is None:
            continue
        entry = by_relative[value]
        anchors.append(
            {
                "scene": marker["scene"],
                "xml_path": entry.text,
                "pool_index": entry.index,
                "pool_relative_offset": pos(value),
                "code_offset": pos(layout.code_start + cursor),
                "operand_width": width,
                "operand_hex": raw.hex(" "),
            }
        )
    anchors.sort(key=lambda item: item["code_offset"]["decimal"])
    return anchors


def runtime_scene_from_anchor(
    runtime_code_offset: int, anchors: list[dict[str, Any]]
) -> str | None:
    offsets = [item["code_offset"]["decimal"] for item in anchors]
    index = bisect.bisect_right(offsets, runtime_code_offset) - 1
    return None if index < 0 else anchors[index]["scene"]


def build_text_occurrences(
    assignments: list[dict[str, Any]], anchors: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    occurrences: list[dict[str, Any]] = []
    ordinals: dict[str, int] = defaultdict(int)
    for item in assignments:
        text = item["text"]
        if not has_japanese(text) or looks_like_path(text) or not text.strip():
            continue
        scene = assignment_scene(item, anchors)
        scene_key = scene or "UNMAPPED"
        ordinals[scene_key] += 1
        occurrences.append(
            {
                "id": f"{scene_key}_TXT_{ordinals[scene_key]:05d}",
                "scene": scene,
                "scene_evidence": "next scene XML reference in bytecode",
                "assignment_slot": item["slot"],
                "pool_index": item["pool_index"],
                "pool_relative_offset": item["pool_relative_offset"],
                "assignment_sequence_offset": item["sequence_offset"],
                "string_opcode_offset": item["string_opcode_offset"],
                "original": text,
            }
        )
    return occurrences


def build_translation_units(
    occurrences: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[int, dict[str, Any]] = {}
    for occurrence in occurrences:
        pool_index = occurrence["pool_index"]
        unit = grouped.setdefault(
            pool_index,
            {
                "id": f"POOL_{pool_index:05d}",
                "pool_index": pool_index,
                "pool_relative_offset": occurrence["pool_relative_offset"],
                "original": occurrence["original"],
                "translation": None,
                "occurrences": [],
            },
        )
        unit["occurrences"].append(
            {
                "occurrence_id": occurrence["id"],
                "scene": occurrence["scene"],
                "assignment_slot": occurrence["assignment_slot"],
                "assignment_sequence_offset": occurrence[
                    "assignment_sequence_offset"
                ],
            }
        )
    units = list(grouped.values())
    for unit in units:
        unit["occurrence_count"] = len(unit["occurrences"])
    return units


def enrich_voice_events(
    runtime: list[dict[str, Any]], anchors: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    ordinals: dict[str, int] = defaultdict(int)
    events: list[dict[str, Any]] = []
    for record in runtime:
        path_scene = record["voice"]["scene_from_path"]
        anchor_scene = runtime_scene_from_anchor(
            record["runtime_sequence_offset"]["decimal"], anchors
        )
        scene = path_scene or anchor_scene
        scene_key = scene or "UNMAPPED"
        ordinals[scene_key] += 1
        item = dict(record)
        item.update(
            {
                "id": f"{scene_key}_VOI_{ordinals[scene_key]:05d}",
                "scene": scene,
                "scene_evidence": {
                    "voice_path_scene": path_scene,
                    "previous_xml_anchor_scene": anchor_scene,
                    "agreement": bool(
                        path_scene and anchor_scene and path_scene == anchor_scene
                    ),
                    "chosen": "voice_path" if path_scene else "previous_xml_anchor",
                },
            }
        )
        events.append(item)
    return events


def build_scene_records(
    anchors: list[dict[str, Any]],
    occurrences: list[dict[str, Any]],
    voice_events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}

    def ensure(scene: str) -> dict[str, Any]:
        return grouped.setdefault(
            scene,
            {
                "scene": scene,
                "xml_paths": [],
                "xml_code_anchors": [],
                "text_occurrence_ids": [],
                "voice_event_ids": [],
            },
        )

    for anchor in anchors:
        record = ensure(anchor["scene"])
        if anchor["xml_path"] not in record["xml_paths"]:
            record["xml_paths"].append(anchor["xml_path"])
        record["xml_code_anchors"].append(anchor["code_offset"])
    for occurrence in occurrences:
        if occurrence["scene"] is not None:
            ensure(occurrence["scene"])["text_occurrence_ids"].append(
                occurrence["id"]
            )
    for event in voice_events:
        if event["scene"] is not None:
            ensure(event["scene"])["voice_event_ids"].append(event["id"])
    scenes = sorted(grouped.values(), key=lambda item: item["scene"])
    for scene in scenes:
        scene["text_occurrence_count"] = len(scene["text_occurrence_ids"])
        scene["voice_event_count"] = len(scene["voice_event_ids"])
    return scenes


def direct_choice_candidates(
    calls: list[dict[str, Any]],
    anchors: list[dict[str, Any]],
    by_index: dict[int, PoolEntry],
) -> list[dict[str, Any]]:
    choice_imports = {
        "AddSelecter", "AddSelecterEx", "AddSelecterPicture", "_AddSelecterPicture"
    }
    grouped: dict[int, dict[str, Any]] = {}
    for symbol in calls:
        if symbol["name"] not in choice_imports:
            continue
        for call in symbol["candidate_calls"]:
            for candidate in call["preceding_string_candidates"]:
                entry = by_index[candidate["pool_index"]]
                if not has_japanese(entry.text) or looks_like_path(entry.text):
                    continue
                item = grouped.setdefault(
                    entry.index,
                    {
                        "status": "DIRECT_SELECTION_ARGUMENT_CANDIDATE",
                        "pool_index": entry.index,
                        "pool_relative_offset": pos(entry.relative_offset),
                        "original": entry.text,
                        "translation": None,
                        "scene": runtime_scene_from_anchor(
                            call["offset"]["decimal"], anchors
                        ),
                        "call_references": [],
                        "caution": (
                            "near an AddSelecter-family import call; instruction boundary "
                            "and argument ownership are not fully proven"
                        ),
                    },
                )
                item["call_references"].append(
                    {"import": symbol["name"], "call_offset": call["offset"]}
                )
    return list(grouped.values())


def build_documents(
    source: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    data, _, layout, entries = load_main(source)
    by_relative = {entry.relative_offset: entry for entry in entries}
    by_index = {entry.index: entry for entry in entries}
    code = data[layout.code_start : layout.code_end]
    symbols = parse_symbol_tables(data, layout)
    labels = {item["name"] for item in symbols["labels"]}
    markers = discover_scene_markers(entries, labels)
    anchors = discover_scene_code_anchors(code, layout, by_relative, markers)
    assignments = scan_message_assignments(code, layout, by_relative)
    occurrences = build_text_occurrences(assignments, anchors)
    translation_units = build_translation_units(occurrences)
    runtime = scan_runtime_message_records(code, layout, by_relative)
    voice_events = enrich_voice_events(runtime, anchors)
    scene_records = build_scene_records(anchors, occurrences, voice_events)
    calls = scan_import_calls(code, layout, symbols["imports"], by_relative)
    choices = direct_choice_candidates(calls, anchors, by_index)

    agreements = sum(event["scene_evidence"]["agreement"] for event in voice_events)
    comparable = sum(
        bool(event["scene_evidence"]["voice_path_scene"])
        and bool(event["scene_evidence"]["previous_xml_anchor_scene"])
        for event in voice_events
    )
    mismatches = [
        {
            "voice_event_id": event["id"],
            "runtime_sequence_offset": event["runtime_sequence_offset"],
            "voice_path": event["voice"]["path"],
            "voice_path_scene": event["scene_evidence"]["voice_path_scene"],
            "previous_xml_anchor_scene": event["scene_evidence"][
                "previous_xml_anchor_scene"
            ],
        }
        for event in voice_events
        if event["scene_evidence"]["voice_path_scene"]
        and event["scene_evidence"]["previous_xml_anchor_scene"]
        and not event["scene_evidence"]["agreement"]
    ]
    summary = {
        "scene_code_anchors": len(anchors),
        "scene_records": len(scene_records),
        "japanese_text_assignment_occurrences": len(occurrences),
        "distinct_translation_units": len(translation_units),
        "runtime_voice_events": len(voice_events),
        "voice_scene_anchor_comparisons": comparable,
        "voice_scene_anchor_agreements": agreements,
        "voice_scene_anchor_mismatches": len(mismatches),
        "direct_selection_argument_candidates": len(choices),
        "line_level_text_voice_links": 0,
    }

    records_doc = {
        "format": "Summer Days Stage 3 scene and message records",
        "schema_version": 3,
        "mode": "read-only partial semantic disassembly",
        "source": input_metadata(source, data),
        "recognised_runtime_shape": (
            "10 <n0> 10 <n1> 10 <n2> 10 <n3> 45 "
            "14 <voice> 14 <character-slot> 14 <lip-pattern> (97|9D) <opaque>"
        ),
        "semantic_boundary": {
            "proven": [
                "text assignment macro and assignment slot",
                "scene XML references in bytecode",
                "voice path, chrN slot and lip-pattern operands",
                "scene grouping independently from XML anchors and voice paths",
            ],
            "unresolved": [
                "four numeric runtime parameters",
                "0x97/0x9D tail operand",
                "line-level text-to-voice pairing",
                "chrN-to-character identity mapping",
                "complete selection-array ownership",
            ],
            "rejected_hypothesis": (
                "runtime parameter_0 is not the text assignment slot: it has only "
                "24 distinct values across thousands of events and creates false matches"
            ),
        },
        "summary": summary,
        "scene_records": scene_records,
        "text_occurrences": occurrences,
        "voice_events": voice_events,
        "scene_code_anchors": anchors,
        "scene_evidence_mismatches": mismatches,
    }

    dialogues_doc = {
        "format": "Summer Days Stage 3 translation units",
        "schema_version": 3,
        "source": input_metadata(source, data),
        "status": "text extraction confirmed; line-level voice and speaker unresolved",
        "translation_policy": (
            "translate each pool_index once; occurrences provide scene and code context"
        ),
        "translation_unit_count": len(translation_units),
        "text_occurrence_count": len(occurrences),
        "translation_units": translation_units,
    }

    choices_doc = {
        "format": "Summer Days direct selection argument candidates",
        "schema_version": 3,
        "source": input_metadata(source, data),
        "status": "candidates only; selection arrays are not fully reconstructed",
        "choice_candidate_count": len(choices),
        "choices": choices,
    }

    agreement_ratio = agreements / comparable if comparable else 0.0
    checks = {
        "source_unmodified": True,
        "all_text_occurrences_have_scene": all(
            occurrence["scene"] is not None for occurrence in occurrences
        ),
        "all_voice_paths_resolve_scene": all(
            event["voice"]["scene_from_path"] is not None for event in voice_events
        ),
        "voice_path_and_anchor_agree_above_99_percent": agreement_ratio > 0.99,
        "no_line_level_text_voice_link_claimed": all(
            event["text_link"] is None for event in voice_events
        ),
        "all_character_slots_match_chrN": all(
            CHARACTER_SLOT_RE.fullmatch(event["character_slot"])
            for event in voice_events
        ),
        "translation_units_are_unique_by_pool_index": len(translation_units)
        == len({unit["pool_index"] for unit in translation_units}),
    }
    validation_doc = {
        "format": "Summer Days Stage 3 validation",
        "schema_version": 3,
        "source": input_metadata(source, data),
        "checks": checks,
        "voice_scene_anchor_agreement_ratio": agreement_ratio,
        "summary": summary,
    }
    validation_doc["all_checks_pass"] = all(checks.values())
    return records_doc, dialogues_doc, choices_doc, validation_doc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Stage 3: agrupa textos e eventos de voz por cena sem inventar links."
    )
    parser.add_argument("input", type=Path, help="rUGP.rio")
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--dialogues", type=Path, required=True)
    parser.add_argument("--choices", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        records, dialogues, choices, validation = build_documents(args.input)
        write_json(args.records, records)
        write_json(args.dialogues, dialogues)
        write_json(args.choices, choices)
        validation["records_sha256"] = sha256_bytes(args.records.read_bytes())
        validation["dialogues_sha256"] = sha256_bytes(args.dialogues.read_bytes())
        validation["choices_sha256"] = sha256_bytes(args.choices.read_bytes())
        write_json(args.validation, validation)
        print(json.dumps(records["summary"], ensure_ascii=False, indent=2))
        print(f"validacao: {'PASS' if validation['all_checks_pass'] else 'FAIL'}")
        return 0 if validation["all_checks_pass"] else 2
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, FormatError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
