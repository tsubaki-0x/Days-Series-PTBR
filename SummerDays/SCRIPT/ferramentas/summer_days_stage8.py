#!/usr/bin/env python3
"""Summer Days Stage 8C: extract, validate and variably repack PT-BR.

This tool targets the verified 2006 rUGP 5.7 build.  Translated strings are
encoded with the Stage 6 PT-BR private CP932 mapping.  They may be shorter or
longer than the Japanese entry: the string pool is rebuilt and every recognised
VM reference is relocated while the encoded instruction widths stay stable.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from summer_days_message_records import (
    build_scene_records,
    build_text_occurrences,
    build_translation_units,
    discover_scene_code_anchors,
    scene_from_voice_path,
)
from summer_days_ptbr_codec import PTBR_PROFILE, decode_runtime_text, encode_text
from summer_days_rsx_tool import (
    FormatError,
    decode_compact_operand,
    load_main,
    sha256_bytes,
    split_pool,
)
from summer_days_vm_disasm import (
    decode_uleb128,
    discover_scene_markers,
    parse_symbol_tables,
    scan_message_assignments,
)
from summer_days_variable_repack import (
    VariablePatch,
    build_relocated_pool,
    build_variable_repack,
    check_width_stability,
)


SCHEMA_VERSION = 8
VOICE_PATH_RE = re.compile(r"\.ogg$", re.IGNORECASE)
CHANNEL_RE = re.compile(r"^chr(?:\d+|MONO)$", re.IGNORECASE)
NUMERIC_VOICE_RE = re.compile(r"^(\d+)$")
SCENE_RE = re.compile(r"^[A-Za-z0-9_-]+$")
EXPECTED_SOURCE_SHA256 = "91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51"


class Stage8Error(RuntimeError):
    pass


# A channel is normally stable in ordinary dialogue, but special animation and
# H-scene code can deliberately route another sound through an auxiliary slot.
# The confidence/evidence fields are exported so this is never mistaken for a
# universal speaker ID table.
CHANNEL_IDENTITIES: dict[str, dict[str, Any]] = {
    "chr0": {"name_ptbr": "Figurante/locutor", "name_jp": None, "confidence": "generic"},
    "chr1": {"name_ptbr": "Makoto Itou", "name_jp": "伊藤誠", "confidence": "confirmed"},
    "chr2": {"name_ptbr": "Setsuna Kiyoura", "name_jp": "清浦刹那", "confidence": "confirmed"},
    "chr3": {"name_ptbr": "Kokoro Katsura", "name_jp": "桂心", "confidence": "confirmed"},
    "chr4": {"name_ptbr": "Itaru", "name_jp": "止", "confidence": "confirmed"},
    "chr5": {"name_ptbr": "Karen Katou", "name_jp": "加藤可憐", "confidence": "confirmed"},
    "chr6": {"name_ptbr": "Sekai Saionji", "name_jp": "西園寺世界", "confidence": "confirmed"},
    "chr7": {"name_ptbr": "Youko Saionji", "name_jp": "西園寺踊子", "confidence": "confirmed"},
    "chr8": {"name_ptbr": "Kotonoha Katsura", "name_jp": "桂言葉", "confidence": "confirmed"},
    "chr9": {"name_ptbr": "Manami Katsura", "name_jp": "桂真奈美", "confidence": "high"},
    "chr10": {"name_ptbr": "Oruha Hashimoto", "name_jp": "橋本織葉", "confidence": "confirmed"},
    "chr11": {"name_ptbr": "Noan Murayama", "name_jp": "村山野杏", "confidence": "confirmed"},
    "chr12": {"name_ptbr": "Ai Yamagata", "name_jp": "山県愛", "confidence": "high"},
    "chr13": {"name_ptbr": "Hikari Kuroda", "name_jp": "黒田光", "confidence": "confirmed"},
    "chr14": {"name_ptbr": "Otome Katou", "name_jp": "加藤乙女", "confidence": "confirmed"},
    "chr15": {"name_ptbr": "Kazuha Nijou", "name_jp": "二条一葉", "confidence": "high"},
    "chr16": {"name_ptbr": "Futaba Nijou", "name_jp": "二条二葉", "confidence": "high"},
    "chr17": {"name_ptbr": "Moeko Itou", "name_jp": "伊藤萌子", "confidence": "high"},
    "chr18": {"name_ptbr": "Taisuke Sawanaga", "name_jp": "澤永泰介", "confidence": "contextual"},
    "chr19": {"name_ptbr": "Canal secundario", "name_jp": None, "confidence": "contextual"},
    "chr20": {"name_ptbr": "Figurante masculino", "name_jp": None, "confidence": "generic"},
    "chr21": {"name_ptbr": "Makoto (canal alternativo)", "name_jp": "伊藤誠", "confidence": "confirmed-special"},
    "chr22": {"name_ptbr": "Mai Kiyoura", "name_jp": "清浦舞", "confidence": "confirmed"},
    "chr25": {"name_ptbr": "Voz sobreposta/efeito", "name_jp": None, "confidence": "not-a-speaker-id"},
    "chrMONO": {"name_ptbr": "Sem alvo de lip-sync", "name_jp": None, "confidence": "not-a-speaker-id"},
}


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def pos(value: int) -> dict[str, Any]:
    return {"decimal": value, "hex": f"0x{value:X}"}


def pos_value(value: dict[str, Any] | int) -> int:
    return value["decimal"] if isinstance(value, dict) else value


def scene_file(scene: str) -> Path:
    if not SCENE_RE.fullmatch(scene):
        raise Stage8Error(f"codigo de cena inseguro: {scene!r}")
    return Path("CENAS") / scene[:2].upper() / f"{scene}.json"


def parse_int(code: bytes, cursor: int) -> tuple[int, int, bytes]:
    if cursor >= len(code) or code[cursor] != 0x10:
        raise FormatError("esperado opcode inteiro 0x10")
    value, width, raw = decode_uleb128(code, cursor + 1)
    return value, cursor + 1 + width, raw


def parse_string(code: bytes, cursor: int, by_relative: dict[int, Any]) -> tuple[Any, int, int, bytes]:
    if cursor >= len(code) or code[cursor] != 0x14:
        raise FormatError("esperado opcode string 0x14")
    value, width, raw = decode_compact_operand(code, cursor)
    if value not in by_relative:
        raise FormatError("referencia fora do pool")
    return by_relative[value], cursor + 1 + width, width, raw


def scan_voice_timeline(code: bytes, layout: Any, by_relative: dict[int, Any], anchors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Decode the verified four-timestamp + three-string timeline record."""
    anchor_offsets = [x["code_offset"]["decimal"] for x in anchors]
    import bisect

    events: list[dict[str, Any]] = []
    scene_ordinals: Counter[str] = Counter()
    for start, opcode in enumerate(code):
        if opcode != 0x10:
            continue
        cursor = start
        numbers: list[int] = []
        try:
            for _ in range(4):
                value, cursor, _ = parse_int(code, cursor)
                numbers.append(value)
            if cursor >= len(code) or code[cursor] != 0x45:
                continue
            cursor += 1
            strings = []
            for _ in range(3):
                entry, cursor, _, _ = parse_string(code, cursor, by_relative)
                strings.append(entry)
            if cursor >= len(code) or code[cursor] not in (0x97, 0x9D):
                continue
        except (FormatError, KeyError):
            continue
        voice, channel, lip = (x.text for x in strings)
        if not VOICE_PATH_RE.search(voice) or not CHANNEL_RE.fullmatch(channel):
            continue
        absolute = layout.code_start + start
        path_scene = scene_from_voice_path(voice)
        index = bisect.bisect_right(anchor_offsets, absolute) - 1
        anchor_scene = anchors[index]["scene"] if index >= 0 else None
        scene = path_scene or anchor_scene
        key = scene or "UNMAPPED"
        scene_ordinals[key] += 1
        stem = Path(voice.replace("\\", "/")).stem
        numeric = NUMERIC_VOICE_RE.fullmatch(stem)
        expected_slot = 2 * int(numeric.group(1)) + 4 if numeric else None
        identity = CHANNEL_IDENTITIES.get(channel, {
            "name_ptbr": None, "name_jp": None, "confidence": "unmapped-channel"
        })
        events.append({
            "id": f"{key}_VOI_{scene_ordinals[key]:05d}",
            "scene": scene,
            "scene_evidence": {"voice_path": path_scene, "previous_xml_anchor": anchor_scene},
            "runtime_sequence_offset": pos(absolute),
            "timing": {"channel_parameter": numbers[0], "start": numbers[1], "end": numbers[2], "sync": numbers[3]},
            "voice_path": voice,
            "voice_file": Path(voice.replace("\\", "/")).name,
            "voice_stem": stem,
            "render_channel": channel,
            "channel_identity": identity,
            "lip_pattern": lip,
            "expected_text_slot": expected_slot,
            "text_link": None,
            "text_link_status": "pending",
        })
    return events


def link_voice_events(events: list[dict[str, Any]], occurrences: list[dict[str, Any]]) -> dict[str, Any]:
    by_key: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for occurrence in occurrences:
        if occurrence.get("scene"):
            by_key[(occurrence["scene"], occurrence["assignment_slot"])].append(occurrence)
    linked = ambiguous = voice_only = nonnumeric = 0
    for event in events:
        slot = event["expected_text_slot"]
        if slot is None:
            event["text_link_status"] = "NON_NUMERIC_VOICE_NAME"
            nonnumeric += 1
            continue
        matches = by_key.get((event.get("scene"), slot), [])
        if len(matches) == 1:
            occurrence = matches[0]
            event["text_link"] = {
                "occurrence_id": occurrence["id"],
                "pool_index": occurrence["pool_index"],
                "assignment_slot": slot,
                "rule": "numeric voice stem N -> assignment slot (2*N)+4",
            }
            event["text_link_status"] = "EXACT_SLOT_FORMULA"
            linked += 1
        elif len(matches) > 1:
            # The compiler can emit the same scene/slot in more than one
            # branch block.  Runtime code follows its own block's assignment,
            # so the nearest preceding assignment is the exact static owner.
            runtime_offset = event["runtime_sequence_offset"]["decimal"]
            preceding = [
                x for x in matches
                if x["assignment_sequence_offset"]["decimal"] < runtime_offset
            ]
            if preceding:
                occurrence = max(
                    preceding,
                    key=lambda x: x["assignment_sequence_offset"]["decimal"],
                )
                event["text_link"] = {
                    "occurrence_id": occurrence["id"],
                    "pool_index": occurrence["pool_index"],
                    "assignment_slot": slot,
                    "rule": (
                        "numeric voice stem N -> slot (2*N)+4; nearest preceding "
                        "assignment resolves duplicate branch slots"
                    ),
                }
                event["text_link_status"] = "EXACT_SLOT_FORMULA_BRANCH_RESOLVED"
                linked += 1
            else:
                event["text_link_status"] = "AMBIGUOUS_DUPLICATE_SLOT"
                event["text_link_candidates"] = [x["id"] for x in matches]
                ambiguous += 1
        else:
            event["text_link_status"] = "VOICE_WITHOUT_TEXT_AT_SLOT"
            voice_only += 1
    return {"linked": linked, "ambiguous": ambiguous, "voice_only": voice_only, "non_numeric": nonnumeric}


def parse_contiguous_arguments(code: bytes, call: int, by_relative: dict[int, Any], max_back: int = 120) -> list[Any]:
    """Return the longest literal-only sequence ending exactly at a call."""
    best: list[Any] = []
    for start in range(max(0, call - max_back), call):
        cursor = start
        values: list[Any] = []
        try:
            while cursor < call:
                if code[cursor] == 0x14:
                    entry, cursor, _, _ = parse_string(code, cursor, by_relative)
                    values.append({"type": "string", "pool_index": entry.index, "value": entry.text})
                elif code[cursor] == 0x10:
                    value, cursor, _ = parse_int(code, cursor)
                    values.append({"type": "integer", "value": value})
                else:
                    raise FormatError("nao literal")
            if cursor == call and len(values) > len(best):
                best = values
        except FormatError:
            pass
    return best


def reconstruct_selections(code: bytes, layout: Any, symbols: dict[str, Any], by_relative: dict[int, Any], anchors: list[dict[str, Any]]) -> dict[str, Any]:
    """Reconstruct route selectors and image-based UI selectors."""
    import bisect
    indexes = {x["name"]: x["index"] for x in symbols["imports"]}
    anchor_offsets = [x["code_offset"]["decimal"] for x in anchors]

    def find_calls(name: str) -> list[dict[str, Any]]:
        if name not in indexes or indexes[name] > 255:
            return []
        pattern = bytes((0x9F, 0x00, indexes[name]))
        result = []
        cursor = 0
        while True:
            found = code.find(pattern, cursor)
            if found < 0:
                break
            cursor = found + 1
            absolute = layout.code_start + found
            ai = bisect.bisect_right(anchor_offsets, absolute) - 1
            result.append({
                "offset": absolute,
                "scene": anchors[ai]["scene"] if ai >= 0 else None,
                "arguments": parse_contiguous_arguments(code, found, by_relative),
            })
        return result

    route_calls = find_calls("AddSelecter")
    picture_calls = find_calls("AddSelecterPicture")
    on_select = find_calls("OnSelect")
    on_select_ex = find_calls("OnSelectEx")

    def group_calls(calls: list[dict[str, Any]], terminators: list[dict[str, Any]], gap: int) -> list[dict[str, Any]]:
        groups: list[list[dict[str, Any]]] = []
        current: list[dict[str, Any]] = []
        for call in calls:
            if current and call["offset"] - current[-1]["offset"] > gap:
                groups.append(current)
                current = []
            current.append(call)
        if current:
            groups.append(current)
        result = []
        term_offsets = [x["offset"] for x in terminators]
        for ordinal, group in enumerate(groups, 1):
            end = group[-1]["offset"]
            ti = bisect.bisect_left(term_offsets, end)
            terminator = terminators[ti] if ti < len(terminators) and term_offsets[ti] - end < 512 else None
            result.append({
                "id": f"SEL_{ordinal:04d}",
                "scene": group[0]["scene"],
                "first_call_offset": pos(group[0]["offset"]),
                "option_count": len(group),
                "options": [x["arguments"] for x in group],
                "terminator": pos(terminator["offset"]) if terminator else None,
            })
        return result

    route_groups = group_calls(route_calls, on_select, 48)
    picture_groups = group_calls(picture_calls, on_select_ex, 128)
    return {
        "format": "Summer Days Stage 8 reconstructed selection structures",
        "schema_version": SCHEMA_VERSION,
        "route_dispatch": {
            "description": "internal route labels; not player-visible dialogue",
            "call_count": len(route_calls),
            "group_count": len(route_groups),
            "groups": route_groups,
        },
        "image_ui": {
            "description": "visible choices and menus are PNG assets, not strings in the dialogue pool",
            "call_count": len(picture_calls),
            "group_count": len(picture_groups),
            "groups": picture_groups,
        },
    }


def build_model(source: Path) -> dict[str, Any]:
    data, _, layout, entries = load_main(source)
    source_hash = sha256_bytes(data)
    by_relative = {x.relative_offset: x for x in entries}
    code = data[layout.code_start:layout.code_end]
    symbols = parse_symbol_tables(data, layout)
    markers = discover_scene_markers(entries, {x["name"] for x in symbols["labels"]})
    anchors = discover_scene_code_anchors(code, layout, by_relative, markers)
    assignments = scan_message_assignments(code, layout, by_relative)
    occurrences = build_text_occurrences(assignments, anchors)
    units = build_translation_units(occurrences)
    voices = scan_voice_timeline(code, layout, by_relative, anchors)
    link_summary = link_voice_events(voices, occurrences)
    scenes = build_scene_records(anchors, occurrences, [])
    selections = reconstruct_selections(code, layout, symbols, by_relative, anchors)
    return {
        "data": data, "layout": layout, "entries": entries,
        "source_hash": source_hash, "occurrences": occurrences,
        "units": units, "voices": voices, "scenes": scenes,
        "selections": selections, "link_summary": link_summary,
    }


def canonical_unit(unit: dict[str, Any], occurrence_by_id: dict[str, dict[str, Any]], voices_by_occurrence: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    occurrences = []
    for ref in unit["occurrences"]:
        item = occurrence_by_id[ref["occurrence_id"]]
        occurrences.append({
            "id": item["id"], "scene": item["scene"],
            "assignment_slot": item["assignment_slot"],
            "assignment_sequence_offset": item["assignment_sequence_offset"],
            "voice_links": voices_by_occurrence.get(item["id"], []),
        })
    return {
        "id": unit["id"], "pool_index": unit["pool_index"],
        "original": unit["original"], "translation": None,
        "original_byte_length": len(unit["original"].encode("cp932")),
        "global_occurrence_count": unit["occurrence_count"],
        "occurrences": occurrences,
    }


def extract_project(source: Path, output: Path) -> dict[str, Any]:
    model = build_model(source)
    if output.exists() and any(output.iterdir()):
        raise Stage8Error(f"a pasta de saida nao esta vazia: {output}")
    output.mkdir(parents=True, exist_ok=True)
    units = model["units"]
    occurrences = model["occurrences"]
    voices = model["voices"]
    occurrence_by_id = {x["id"]: x for x in occurrences}
    unit_by_pool = {x["pool_index"]: x for x in units}
    voices_by_occurrence: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in voices:
        link = event.get("text_link")
        if link:
            voices_by_occurrence[link["occurrence_id"]].append({
                "voice_event_id": event["id"], "voice_path": event["voice_path"],
                "render_channel": event["render_channel"],
                "speaker": event["channel_identity"], "timing": event["timing"],
                "link_status": event["text_link_status"],
            })

    scenes_by_unit: dict[int, set[str]] = {}
    for unit in units:
        scenes_by_unit[unit["pool_index"]] = {x["scene"] for x in unit["occurrences"] if x["scene"]}
    shared = {pool for pool, scenes in scenes_by_unit.items() if len(scenes) > 1}
    occurrences_by_scene: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in occurrences:
        if item.get("scene"):
            occurrences_by_scene[item["scene"]].append(item)
    voices_by_scene: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in voices:
        if event.get("scene"):
            voices_by_scene[event["scene"]].append(event)

    scene_index = []
    written_units: set[int] = set()
    for scene in sorted(occurrences_by_scene):
        timeline = sorted(occurrences_by_scene[scene], key=lambda x: pos_value(x["assignment_sequence_offset"]))
        pools = []
        for item in timeline:
            if item["pool_index"] not in pools:
                pools.append(item["pool_index"])
        local_pools = [x for x in pools if x not in shared]
        shared_pools = [x for x in pools if x in shared]
        written_units.update(local_pools)
        doc = {
            "format": "Summer Days Stage 8 scene translation file",
            "schema_version": SCHEMA_VERSION,
            "source": {"sha256": model["source_hash"]},
            "scene": scene,
            "instructions": "Edite somente o campo translation. Preserve todos os demais campos.",
            "translation_units": [canonical_unit(unit_by_pool[x], occurrence_by_id, voices_by_occurrence) for x in local_pools],
            "shared_references": [{
                "pool_index": x, "id": unit_by_pool[x]["id"],
                "original": unit_by_pool[x]["original"],
                "owner_file": "TEXTOS_COMPARTILHADOS.json",
            } for x in shared_pools],
            "timeline": [{
                "order": i, "occurrence_id": x["id"], "pool_index": x["pool_index"],
                "assignment_slot": x["assignment_slot"], "original": x["original"],
                "voice_links": voices_by_occurrence.get(x["id"], []),
            } for i, x in enumerate(timeline, 1)],
            "unlinked_voice_events": [{
                "id": x["id"], "voice_path": x["voice_path"],
                "render_channel": x["render_channel"], "speaker": x["channel_identity"],
                "expected_text_slot": x["expected_text_slot"], "status": x["text_link_status"],
            } for x in voices_by_scene.get(scene, []) if not x.get("text_link")],
        }
        rel = scene_file(scene)
        write_json(output / rel, doc)
        scene_index.append({"scene": scene, "file": rel.as_posix(), "units": len(local_pools), "occurrences": len(timeline)})

    shared_doc = {
        "format": "Summer Days Stage 8 shared translation file", "schema_version": SCHEMA_VERSION,
        "source": {"sha256": model["source_hash"]},
        "instructions": "Edite somente translation; estas unidades aparecem em mais de uma cena.",
        "translation_units": [canonical_unit(unit_by_pool[x], occurrence_by_id, voices_by_occurrence) for x in sorted(shared)],
    }
    write_json(output / "TEXTOS_COMPARTILHADOS.json", shared_doc)
    written_units.update(shared)
    selections = dict(model["selections"])
    selections["source"] = {"sha256": model["source_hash"]}
    write_json(output / "ESCOLHAS_E_ROTAS.json", selections)
    channel_doc = {
        "format": "Summer Days Stage 8 voice/render channel identities",
        "schema_version": SCHEMA_VERSION,
        "important": "chrN is a lip-sync/render channel. It is not universally the speaker ID; special and overlay channels are explicitly marked.",
        "channels": CHANNEL_IDENTITIES,
        "event_counts": dict(sorted(Counter(x["render_channel"] for x in voices).items())),
    }
    write_json(output / "PERSONAGENS_E_CANAIS.json", channel_doc)
    write_json(output / "INDICE_CENAS.json", {
        "format": "Summer Days Stage 8 scene index", "schema_version": SCHEMA_VERSION,
        "source": {"sha256": model["source_hash"]}, "scenes": scene_index,
    })

    with (output / "TODOS_TEXTOS.tsv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(("unit_id", "pool_index", "scenes", "original", "translation"))
        for unit in sorted(units, key=lambda x: x["pool_index"]):
            writer.writerow((unit["id"], unit["pool_index"], ",".join(sorted(scenes_by_unit[unit["pool_index"]])), unit["original"].replace("\n", "\\n"), ""))

    report = {
        "format": "Summer Days Stage 8 complete extraction validation", "schema_version": SCHEMA_VERSION,
        "source": {"file": source.name, "sha256": model["source_hash"], "size": len(model["data"])},
        "summary": {
            "scene_files": len(scene_index), "text_occurrences": len(occurrences),
            "translation_units": len(units), "shared_units": len(shared),
            "voice_timeline_events": len(voices), **model["link_summary"],
            "route_selection_groups": model["selections"]["route_dispatch"]["group_count"],
            "image_selection_groups": model["selections"]["image_ui"]["group_count"],
        },
        "checks": {
            "all_units_written_once": written_units == set(unit_by_pool),
            "all_occurrences_have_scene": all(x.get("scene") for x in occurrences),
            "all_exact_voice_links_resolve_occurrence": all(
                not x.get("text_link") or x["text_link"]["occurrence_id"] in occurrence_by_id for x in voices
            ),
            "no_ambiguous_formula_links": model["link_summary"]["ambiguous"] == 0,
        },
    }
    report["all_checks_pass"] = all(report["checks"].values())
    write_json(output / "RELATORIO_EXTRACAO.json", report)
    readme = f"""SUMMER DAYS PT-BR - STAGE 8C VARIAVEL
Credito do patch: SUZU

EXTRACAO CONCLUIDA

- {len(units)} unidades unicas de traducao em {len(scene_index)} arquivos de cena.
- {model['link_summary']['linked']} eventos de voz vinculados por slot exato.
- Escolhas reconstruidas em ESCOLHAS_E_ROTAS.json. As opcoes visiveis sao imagens PNG;
  os AddSelecter de texto sao rotulos internos de rota e nao devem ser traduzidos.
- PERSONAGENS_E_CANAIS.json explica os canais chrN e marca canais especiais.

TRADUCAO

Edite apenas translation nos JSON de CENAS e em TEXTOS_COMPARTILHADOS.json.
Nao edite original, pool_index, IDs, slots, vozes ou hashes.
Use UTF-8. O validador aceita os glifos PT-BR da fonte Stage 6.

Depois execute os validadores e o repack da Stage 8C na pasta do kit.
O repack e variavel: cada fala pode ser maior ou menor que o original. O pool e
reconstruido e as referencias reconhecidas da VM sao realocadas automaticamente.
"""
    (output / "LEIA-ME_PROJETO.txt").write_text(readme, encoding="utf-8")
    if not report["all_checks_pass"]:
        raise Stage8Error("validacao interna da extracao falhou")
    return report


def load_project_units(project: Path) -> list[dict[str, Any]]:
    files = sorted((project / "CENAS").rglob("*.json"))
    shared = project / "TEXTOS_COMPARTILHADOS.json"
    if not files or not shared.is_file():
        raise Stage8Error("projeto incompleto: CENAS ou TEXTOS_COMPARTILHADOS.json ausente")
    result = []
    for path in [*files, shared]:
        try:
            doc = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise Stage8Error(f"JSON invalido em {path}: {exc}") from exc
        units = doc.get("translation_units")
        if not isinstance(units, list):
            raise Stage8Error(f"translation_units ausente em {path}")
        for unit in units:
            result.append({**unit, "_file": str(path)})
    return result


def validate_project(source: Path, project: Path, report_path: Path, canonical_path: Path | None = None) -> dict[str, Any]:
    model = build_model(source)
    source_units = {x["pool_index"]: x for x in model["units"]}
    supplied = load_project_units(project)
    seen: set[int] = set()
    errors = []
    warnings = []
    imported = []
    for ordinal, unit in enumerate(supplied):
        index = unit.get("pool_index")
        if not isinstance(index, int) or index not in source_units:
            errors.append({"file": unit.get("_file"), "error": "pool_index inexistente/invalido", "value": index})
            continue
        if index in seen:
            errors.append({"file": unit.get("_file"), "pool_index": index, "error": "pool_index duplicado"})
            continue
        seen.add(index)
        original = source_units[index]["original"]
        if unit.get("original") != original:
            errors.append({"file": unit.get("_file"), "pool_index": index, "error": "original foi alterado"})
            continue
        translation = unit.get("translation")
        if translation in (None, ""):
            continue
        if not isinstance(translation, str) or "\x00" in translation:
            errors.append({"file": unit.get("_file"), "pool_index": index, "error": "translation invalida ou contem NUL"})
            continue
        if translation == original:
            continue
        target = len(original.encode("cp932"))
        try:
            encoded = encode_text(translation, PTBR_PROFILE)
        except UnicodeEncodeError as exc:
            errors.append({
                "file": unit.get("_file"), "pool_index": index,
                "error": f"caractere nao representavel em CP932/EUDC: {exc}",
                "original": original, "translation": translation,
            })
            continue
        actual = len(encoded)
        imported.append({
            "id": source_units[index]["id"], "pool_index": index,
            "original": original, "translation": translation,
            "encoded_hex": encoded.hex(),
            "original_byte_length": target,
            "translation_byte_length": actual,
            "byte_delta": actual - target,
            "exceeds_original_slot": actual > target,
        })
    missing = sorted(set(source_units) - seen)
    if missing:
        errors.append({"error": "unidades ausentes no projeto", "count": len(missing), "first_pool_indices": missing[:50]})
    predicted_pool_size = model["layout"].pool_size
    predicted_pool_delta = 0
    boundary_filler_bytes = 0
    if not errors:
        patches = [
            VariablePatch(
                pool_index=item["pool_index"],
                original=item["original"],
                translation=item["translation"],
                original_bytes=model["entries"][item["pool_index"]].raw,
                translated_bytes=bytes.fromhex(item["encoded_hex"]),
            )
            for item in imported
        ]
        new_pool, old_to_new, _predicted, boundary = build_relocated_pool(
            model["entries"], patches
        )
        crossings = check_width_stability(model["entries"], old_to_new)
        if crossings:
            first = crossings[0]
            errors.append({
                "error": "o conjunto das traducoes iniciais ultrapassa a regiao compacta 0x8000",
                "detail": (
                    "nao existe limite individual por fala, mas as entradas com referencias "
                    "curtas precisam caber juntas antes de 0x8000"
                ),
                "first_crossing": first,
                "crossing_count": len(crossings),
            })
        predicted_pool_size = len(new_pool)
        predicted_pool_delta = len(new_pool) - model["layout"].pool_size
        boundary_filler_bytes = boundary["filler_bytes"]
    untranslated = len(source_units) - len(imported)
    if untranslated:
        warnings.append(f"{untranslated} unidades continuam sem traducao e permanecerao em japones")
    over_original = sum(item["exceeds_original_slot"] for item in imported)
    if over_original:
        warnings.append(
            f"{over_original} traducoes excedem o slot original; Stage 8C reconstruira o pool"
        )
    report = {
        "format": "Summer Days Stage 8C variable translation validation", "schema_version": "8C",
        "source": {"sha256": model["source_hash"]},
        "summary": {
            "expected_units": len(source_units), "seen_units": len(seen),
            "translated_units": len(imported), "untranslated_units": untranslated,
            "translations_larger_than_original": over_original,
            "predicted_pool_size": predicted_pool_size,
            "predicted_pool_delta": predicted_pool_delta,
            "boundary_filler_bytes": boundary_filler_bytes,
            "error_count": len(errors),
        },
        "errors": errors, "warnings": warnings, "all_checks_pass": not errors,
    }
    write_json(report_path, report)
    if canonical_path is not None and not errors:
        write_json(canonical_path, {
            "format": "Summer Days Stage 8C canonical imported translations",
            "schema_version": "8C", "source": {"sha256": model["source_hash"]},
            "encoding_profile": PTBR_PROFILE, "translation_units": imported,
        })
    return report


def changed_only_in_ranges(before: bytes, after: bytes, ranges: list[tuple[int, int]]) -> bool:
    if len(before) != len(after):
        return False
    return all(any(a <= i < b for a, b in ranges) for i, (x, y) in enumerate(zip(before, after)) if x != y)


def repack(source: Path, project: Path, output: Path, report_path: Path, canonical_path: Path) -> dict[str, Any]:
    validation = validate_project(source, project, report_path.with_name("VALIDACAO_TRADUCAO.json"), canonical_path)
    if not validation["all_checks_pass"]:
        raise Stage8Error(f"traducao invalida; veja {report_path.with_name('VALIDACAO_TRADUCAO.json')}")
    return build_variable_repack(source, canonical_path, output, report_path)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Summer Days Stage 8C com repack variavel")
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("extract")
    e.add_argument("input", type=Path); e.add_argument("--output", type=Path, required=True)
    v = sub.add_parser("validate")
    v.add_argument("input", type=Path); v.add_argument("--project", type=Path, required=True); v.add_argument("--report", type=Path, required=True); v.add_argument("--canonical", type=Path)
    r = sub.add_parser("repack")
    r.add_argument("input", type=Path); r.add_argument("--project", type=Path, required=True); r.add_argument("--output", type=Path, required=True); r.add_argument("--report", type=Path, required=True); r.add_argument("--canonical", type=Path, required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "extract":
            report = extract_project(args.input, args.output)
        elif args.command == "validate":
            report = validate_project(args.input, args.project, args.report, args.canonical)
        else:
            report = repack(args.input, args.project, args.output, args.report, args.canonical)
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        print("PASS" if report["all_checks_pass"] else "FAIL")
        return 0 if report["all_checks_pass"] else 2
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, FormatError, Stage8Error) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
