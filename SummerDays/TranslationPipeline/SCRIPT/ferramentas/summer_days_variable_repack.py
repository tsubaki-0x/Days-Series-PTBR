#!/usr/bin/env python3
"""Stage 8C variable-length pool repacker for Summer Days ``rUGP.rio``.

This stage rebuilds the CP932 pool, relocates every recognised compact 0x14
pool reference without changing its encoded width, updates the internal pool
size and serialized ``main.rsx`` object size, shifts the post-pool tables, and
reconstructs the trailing duplicated suffix while preserving its intentional
byte differences.

Individual strings may grow or shrink freely.  The VM has one compact-operand
boundary at 0x8000: references below it occupy two bytes and references at or
above it occupy four.  If translated early strings shrink, an unreferenced,
valid CP932 filler keeps the long-reference region on the correct side of the
boundary.  A real aggregate overflow of the short-reference region is refused.
With bytecode length unchanged, VM branches, exports, labels and post-pool code
offsets stay valid.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from summer_days_rsx_tool import (
    FormatError,
    PoolEntry,
    ScriptLayout,
    decode_compact_operand,
    discover_scripts,
    encode_compact_operand,
    load_main,
    select_main_script,
    sha256_bytes,
    split_pool,
    write_json,
)
from summer_days_vm_disasm import parse_symbol_tables
from summer_days_ptbr_codec import (
    STANDARD_PROFILE,
    SUPPORTED_PROFILES,
    decode_runtime_text,
    encode_text,
)


MAIN_RECORD_MARKER = b"\x08main.rsx\x08\xc0\x00\x17\x80"
MAIN_RECORD_ENCODED_SIZE_DELTA = 18
SIZE_MAGIC = 0xE7B5D9F8
EXPECTED_UNREFERENCED_POOL_INDICES = {1692}
EXPECTED_REFERENCE_COUNT = 499476


class VariableRepackError(RuntimeError):
    """Raised when safe stable-width relocation cannot be proven."""


@dataclass(frozen=True)
class VariablePatch:
    pool_index: int
    original: str
    translation: str
    original_bytes: bytes
    translated_bytes: bytes


@dataclass(frozen=True)
class TailBlueprint:
    source_start: int
    tail_start: int
    original_length: int
    differences: tuple[tuple[int, int, int], ...]
    # difference tuple: (primary_absolute_offset, primary_byte, trailing_byte)


def pos(value: int) -> dict[str, Any]:
    return {"decimal": value, "hex": f"0x{value:X}"}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rol32(value: int, count: int) -> int:
    count &= 31
    value &= 0xFFFFFFFF
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def encode_object_size(size: int) -> int:
    if not 0 <= size <= 0xFFFFFFFF:
        raise VariableRepackError(f"tamanho de objeto fora de uint32: {size}")
    return (SIZE_MAGIC + rol32(size, 13) + (size & 0xFFF)) & 0xFFFFFFFF


def find_main_record_size_field(data: bytes, layout: ScriptLayout) -> int:
    matches: list[int] = []
    cursor = 0
    while True:
        found = data.find(MAIN_RECORD_MARKER, cursor, layout.payload_start)
        if found < 0:
            break
        matches.append(found)
        cursor = found + 1
    if len(matches) != 1:
        raise VariableRepackError(
            f"registro main.rsx ambiguo/ausente: {len(matches)} ocorrencias"
        )
    return matches[0] + MAIN_RECORD_ENCODED_SIZE_DELTA


def load_variable_patches(
    translations_path: Path,
    entries: list[PoolEntry],
    source_sha256: str,
) -> tuple[list[VariablePatch], dict[str, Any]]:
    try:
        document = json.loads(translations_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise VariableRepackError(f"JSON de traducao invalido: {exc}") from exc
    if not isinstance(document, dict) or not isinstance(
        document.get("translation_units"), list
    ):
        raise VariableRepackError("campo translation_units ausente ou invalido")
    expected_sha = ((document.get("source") or {}).get("sha256"))
    if expected_sha and expected_sha != source_sha256:
        raise VariableRepackError(
            "SHA-256 da origem difere do registrado no arquivo de traducao"
        )

    encoding_profile = document.get("encoding_profile", STANDARD_PROFILE)
    if encoding_profile not in SUPPORTED_PROFILES:
        raise VariableRepackError(
            f"perfil de codificacao desconhecido: {encoding_profile}"
        )
    by_index = {entry.index: entry for entry in entries}
    seen: set[int] = set()
    patches: list[VariablePatch] = []
    for ordinal, unit in enumerate(document["translation_units"]):
        if not isinstance(unit, dict) or not isinstance(unit.get("pool_index"), int):
            raise VariableRepackError(f"translation_units[{ordinal}] invalido")
        index = unit["pool_index"]
        if index in seen:
            raise VariableRepackError(f"pool_index duplicado: {index}")
        seen.add(index)
        entry = by_index.get(index)
        if entry is None:
            raise VariableRepackError(f"pool_index inexistente: {index}")
        if unit.get("original") != entry.text:
            raise VariableRepackError(f"texto original diverge no pool_index {index}")
        translation = unit.get("translation")
        if translation is None or translation == entry.text:
            continue
        if not isinstance(translation, str):
            raise VariableRepackError(f"translation invalida no pool_index {index}")
        if "\x00" in translation:
            raise VariableRepackError(f"translation contem NUL no pool_index {index}")
        try:
            encoded = encode_text(translation, encoding_profile)
        except UnicodeEncodeError as exc:
            raise VariableRepackError(
                f"translation nao representavel no perfil {encoding_profile} "
                f"no pool_index {index}: {exc}"
            ) from exc
        patches.append(
            VariablePatch(index, entry.text, translation, entry.raw, encoded)
        )
    return patches, document


def build_relocated_pool(
    entries: list[PoolEntry], patches: list[VariablePatch]
) -> tuple[bytes, dict[int, int], list[PoolEntry], dict[str, Any]]:
    patch_by_index = {patch.pool_index: patch for patch in patches}
    first_long = next(
        (entry for entry in entries if entry.relative_offset >= 0x8000), None
    )
    low_entries = [
        entry for entry in entries if entry.relative_offset < 0x8000
    ]
    high_entries = [
        entry for entry in entries if entry.relative_offset >= 0x8000
    ]

    def raw_for(entry: PoolEntry) -> bytes:
        patch = patch_by_index.get(entry.index)
        return patch.translated_bytes if patch else entry.raw

    def text_for(entry: PoolEntry) -> str:
        patch = patch_by_index.get(entry.index)
        return patch.translation if patch else entry.text

    old_to_new: dict[int, int] = {}
    chunks: list[bytes] = []
    cursor = 0
    suffix_alias_count = 0
    suffix_saved_bytes = 0
    short_region_mode = "original-order"

    normal_starts: dict[int, int] = {}
    normal_cursor = 0
    for entry in low_entries:
        normal_starts[entry.index] = normal_cursor
        normal_cursor += len(raw_for(entry)) + 1

    low_overflow = any(start >= 0x8000 for start in normal_starts.values())
    if patches and low_overflow:
        # Compact operands only care about a byte offset.  A string that is an
        # exact suffix of another can safely point inside the longer string and
        # share its terminating NUL.  The original pool did not apply this
        # standard string-table optimisation; using it only on overflow frees
        # enough compact-region space without shortening any translation.
        short_region_mode = "suffix-pooled"
        roots: list[PoolEntry] = []
        root_for: dict[int, PoolEntry] = {}
        for entry in sorted(low_entries, key=lambda item: (-len(raw_for(item)), item.index)):
            raw = raw_for(entry)
            root = next(
                (candidate for candidate in roots if raw_for(candidate).endswith(raw)),
                None,
            )
            if root is None:
                roots.append(entry)
                root_for[entry.index] = entry
            else:
                root_for[entry.index] = root
                suffix_alias_count += 1
                suffix_saved_bytes += len(raw) + 1

        root_offsets: dict[int, int] = {}
        root_ids = {entry.index for entry in roots}
        for entry in low_entries:
            if entry.index not in root_ids:
                continue
            raw = raw_for(entry)
            root_offsets[entry.index] = cursor
            chunks.append(raw + b"\x00")
            cursor += len(raw) + 1
        for entry in low_entries:
            root = root_for[entry.index]
            root_raw = raw_for(root)
            raw = raw_for(entry)
            offset = root_offsets[root.index] + len(root_raw) - len(raw)
            old_to_new[entry.relative_offset] = offset
    else:
        for entry in low_entries:
            raw = raw_for(entry)
            old_to_new[entry.relative_offset] = cursor
            chunks.append(raw + b"\x00")
            cursor += len(raw) + 1

    filler_bytes = 0
    low_size_before_filler = cursor
    if patches and first_long is not None and cursor < first_long.relative_offset:
        # Keep the first four-byte reference at its original offset when the
        # compact region shrinks.  This unreferenced CP932 filler is invisible.
        filler_bytes = first_long.relative_offset - cursor
        chunks.append(b" " * (filler_bytes - 1) + b"\x00")
        cursor += filler_bytes

    for entry in high_entries:
        raw = raw_for(entry)
        old_to_new[entry.relative_offset] = cursor
        chunks.append(raw + b"\x00")
        cursor += len(raw) + 1

    rebuilt_entries = [
        PoolEntry(
            entry.index,
            old_to_new[entry.relative_offset],
            0,
            raw_for(entry),
            text_for(entry),
        )
        for entry in entries
    ]
    boundary = {
        "first_long_pool_index": first_long.index if first_long else None,
        "first_long_old_offset": first_long.relative_offset if first_long else None,
        "short_region_size_before_filler": low_size_before_filler,
        "filler_bytes": filler_bytes,
        "short_region_mode": short_region_mode,
        "suffix_alias_count": suffix_alias_count,
        "suffix_saved_bytes": suffix_saved_bytes,
        "first_long_new_offset": (
            old_to_new[first_long.relative_offset] if first_long else None
        ),
    }
    return b"".join(chunks), old_to_new, rebuilt_entries, boundary


def raw_pool_entry_at(pool: bytes, offset: int) -> bytes:
    if not 0 <= offset < len(pool):
        raise VariableRepackError(f"offset reconstruido fora do pool: 0x{offset:X}")
    end = pool.find(b"\x00", offset)
    if end < 0:
        raise VariableRepackError(f"entrada reconstruida sem NUL em 0x{offset:X}")
    return pool[offset:end]


def compact_width(value: int) -> int:
    return len(encode_compact_operand(value))


def check_width_stability(
    entries: list[PoolEntry], old_to_new: dict[int, int]
) -> list[dict[str, Any]]:
    crossings: list[dict[str, Any]] = []
    for entry in entries:
        new_offset = old_to_new[entry.relative_offset]
        old_width = compact_width(entry.relative_offset)
        new_width = compact_width(new_offset)
        if old_width != new_width:
            crossings.append(
                {
                    "pool_index": entry.index,
                    "old_offset": entry.relative_offset,
                    "new_offset": new_offset,
                    "old_width": old_width,
                    "new_width": new_width,
                }
            )
    return crossings


def relocate_code_references(
    code: bytes,
    old_to_new: dict[int, int],
) -> tuple[bytes, list[dict[str, Any]], Counter[int]]:
    rebuilt = bytearray(code)
    relocations: list[dict[str, Any]] = []
    reference_counts: Counter[int] = Counter()
    cursor = 0
    while cursor < len(code):
        if code[cursor] != 0x14:
            cursor += 1
            continue
        try:
            old_offset, old_width, old_raw = decode_compact_operand(code, cursor)
        except FormatError:
            cursor += 1
            continue
        if old_offset not in old_to_new:
            cursor += 1
            continue
        new_offset = old_to_new[old_offset]
        new_raw = encode_compact_operand(new_offset)
        if len(new_raw) != old_width:
            raise VariableRepackError(
                f"referencia 0x14 em +0x{cursor:X} mudaria de {old_width} "
                f"para {len(new_raw)} bytes"
            )
        rebuilt[cursor + 1 : cursor + 1 + old_width] = new_raw
        reference_counts[old_offset] += 1
        if old_offset != new_offset:
            relocations.append(
                {
                    "code_relative_opcode_offset": cursor,
                    "old_pool_offset": old_offset,
                    "new_pool_offset": new_offset,
                    "operand_width": old_width,
                    "old_operand_hex": old_raw.hex(" "),
                    "new_operand_hex": new_raw.hex(" "),
                }
            )
        # A valid 0x14 operand owns its operand bytes.  Skipping them prevents
        # a byte 0x14 inside the operand from being patched as a second,
        # overlapping instruction candidate.
        cursor += 1 + old_width
    return bytes(rebuilt), relocations, reference_counts


def iter_reference_sites(code: bytes, valid_offsets: set[int]):
    cursor = 0
    while cursor < len(code):
        if code[cursor] == 0x14:
            try:
                value, width, raw = decode_compact_operand(code, cursor)
            except FormatError:
                pass
            else:
                if value in valid_offsets:
                    yield cursor, value, width, raw
                    cursor += 1 + width
                    continue
        cursor += 1


def derive_tail_blueprint(data: bytes, payload_end: int) -> TailBlueprint:
    if not 0 < payload_end < len(data):
        raise VariableRepackError("fim do payload principal invalido")
    trailing = data[payload_end:]
    source_start = payload_end - len(trailing)
    if source_start < 0:
        raise VariableRepackError("regiao final maior que o prefixo disponivel")
    primary = data[source_start:payload_end]
    if len(primary) != len(trailing):
        raise VariableRepackError("sufixo primario e copia final tem tamanhos diferentes")
    differences = tuple(
        (source_start + index, primary_byte, trailing_byte)
        for index, (primary_byte, trailing_byte) in enumerate(zip(primary, trailing))
        if primary_byte != trailing_byte
    )
    return TailBlueprint(source_start, payload_end, len(trailing), differences)


def rebuild_trailing_copy(
    rebuilt_primary: bytes,
    blueprint: TailBlueprint,
    old_pool_end: int,
    pool_delta: int,
) -> bytes:
    new_payload_end = blueprint.tail_start + pool_delta
    if len(rebuilt_primary) != new_payload_end:
        raise VariableRepackError("prefixo reconstruido nao termina no novo payload")
    trailing = bytearray(rebuilt_primary[blueprint.source_start:new_payload_end])
    for primary_offset, _primary_byte, trailing_byte in blueprint.differences:
        shifted_primary = (
            primary_offset + pool_delta
            if primary_offset >= old_pool_end
            else primary_offset
        )
        relative = shifted_primary - blueprint.source_start
        if not 0 <= relative < len(trailing):
            raise VariableRepackError("diferenca da copia final saiu dos limites")
        trailing[relative] = trailing_byte
    return bytes(trailing)


def snapshot_symbols(symbols: dict[str, Any]) -> dict[str, Any]:
    return {
        "imports": [(item["index"], item["name"]) for item in symbols["imports"]],
        "exports": [
            (item["index"], item["name"], item["relative_code_offset"]["decimal"])
            for item in symbols["exports"]
        ],
        "labels": [
            (item["index"], item["name"], item["relative_code_offset"]["decimal"])
            for item in symbols["labels"]
        ],
    }


def build_variable_repack(
    source_path: Path,
    translations_path: Path | None,
    output_path: Path,
    validation_path: Path,
) -> dict[str, Any]:
    if source_path.resolve() == output_path.resolve():
        raise VariableRepackError("a saida nao pode sobrescrever a origem")
    data, _scripts, layout, entries = load_main(source_path)
    source_hash = sha256_bytes(data)
    symbols = parse_symbol_tables(data, layout)
    old_payload_end = symbols["layout"]["payload_end_exclusive"]["decimal"]
    if old_payload_end >= len(data):
        raise VariableRepackError("arquivo nao contem a regiao final duplicada")
    blueprint = derive_tail_blueprint(data, old_payload_end)

    if translations_path is None:
        patches: list[VariablePatch] = []
        translation_document: dict[str, Any] | None = None
    else:
        patches, translation_document = load_variable_patches(
            translations_path, entries, source_hash
        )

    new_pool, old_to_new, predicted_entries, boundary = build_relocated_pool(
        entries, patches
    )
    crossings = check_width_stability(entries, old_to_new)
    if crossings:
        first = crossings[0]
        raise VariableRepackError(
            "realocacao cruza o limite 0x8000; primeira entrada: "
            f"pool_index={first['pool_index']}, old=0x{first['old_offset']:X}, "
            f"new=0x{first['new_offset']:X}"
        )

    old_code = data[layout.code_start : layout.code_end]
    new_code, relocations, old_reference_counts = relocate_code_references(
        old_code, old_to_new
    )
    missing_references = [
        entry.index for entry in entries if old_reference_counts[entry.relative_offset] == 0
    ]
    if set(missing_references) != EXPECTED_UNREFERENCED_POOL_INDICES:
        raise VariableRepackError(
            "conjunto inesperado de entradas sem referencia 0x14 reconhecida: "
            f"{missing_references[:50]}"
        )

    old_pool = data[layout.pool_start : layout.pool_end]
    pool_delta = len(new_pool) - len(old_pool)
    post_pool = data[layout.pool_end:old_payload_end]
    rebuilt_primary = bytearray()
    rebuilt_primary += data[: layout.code_start]
    rebuilt_primary += new_code
    rebuilt_primary += struct.pack("<I", len(new_pool))
    rebuilt_primary += new_pool
    rebuilt_primary += post_pool
    new_payload_end = old_payload_end + pool_delta
    if len(rebuilt_primary) != new_payload_end:
        raise VariableRepackError("calculo do novo fim de payload divergiu")

    size_field = find_main_record_size_field(data, layout)
    old_payload_size = old_payload_end - layout.payload_start
    new_payload_size = old_payload_size + pool_delta
    original_encoded_size = struct.unpack_from("<I", data, size_field)[0]
    if original_encoded_size != encode_object_size(old_payload_size):
        raise VariableRepackError("tamanho codificado original de main.rsx nao confere")
    struct.pack_into("<I", rebuilt_primary, size_field, encode_object_size(new_payload_size))

    rebuilt_tail = rebuild_trailing_copy(
        bytes(rebuilt_primary), blueprint, layout.pool_end, pool_delta
    )
    rebuilt = bytes(rebuilt_primary) + rebuilt_tail
    expected_size = len(data) + 2 * pool_delta

    # Parse the rebuilt image independently.
    rebuilt_scripts = discover_scripts(rebuilt)
    rebuilt_layout = select_main_script(rebuilt_scripts)
    rebuilt_entries = split_pool(
        rebuilt[rebuilt_layout.pool_start : rebuilt_layout.pool_end],
        rebuilt_layout.pool_start,
    )
    rebuilt_symbols = parse_symbol_tables(rebuilt, rebuilt_layout)
    rebuilt_code = rebuilt[rebuilt_layout.code_start : rebuilt_layout.code_end]

    # Verify every recognised reference at the original code position.
    reference_targets_ok = True
    for cursor, old_offset, width, _ in iter_reference_sites(
        old_code, set(old_to_new)
    ):
        new_offset, new_width, _ = decode_compact_operand(rebuilt_code, cursor)
        if new_width != width or new_offset != old_to_new[old_offset]:
            reference_targets_ok = False
            break

    new_duplicate_pool_start = (
        new_payload_end + (layout.pool_start - blueprint.source_start)
    )
    duplicate_pool = rebuilt[
        new_duplicate_pool_start : new_duplicate_pool_start + len(new_pool)
    ]
    patch_by_index = {patch.pool_index: patch for patch in patches}
    encoding_profile = (
        (translation_document or {}).get("encoding_profile", STANDARD_PROFILE)
    )
    texts_ok = all(
        raw_pool_entry_at(new_pool, old_to_new[entry.relative_offset])
        == (
            patch_by_index[index].translated_bytes
            if index in patch_by_index
            else entry.raw
        )
        for index, entry in enumerate(entries)
    )
    translated_roundtrip_ok = all(
        decode_runtime_text(
            raw_pool_entry_at(
                new_pool,
                old_to_new[entries[patch.pool_index].relative_offset],
            ),
            encoding_profile,
        )
        == patch.translation
        for patch in patches
    )
    check_map = {
        "source_unmodified_in_memory": sha256_bytes(data) == source_hash,
        "output_size_matches_double_pool_delta": len(rebuilt) == expected_size,
        "code_size_unchanged": rebuilt_layout.code_size == layout.code_size,
        "code_start_unchanged": rebuilt_layout.code_start == layout.code_start,
        "pool_start_unchanged": rebuilt_layout.pool_start == layout.pool_start,
        "pool_size_updated": rebuilt_layout.pool_size == len(new_pool),
        "all_source_pool_entries_preserved": texts_ok,
        "rebuilt_pool_is_cp932_parseable": bool(rebuilt_entries),
        "all_texts_decode_as_requested": texts_ok,
        "translated_texts_roundtrip_through_profile": translated_roundtrip_ok,
        "all_recognised_references_relocated": reference_targets_ok,
        "recognised_reference_count_matches_verified_scan":
        sum(old_reference_counts.values()) == EXPECTED_REFERENCE_COUNT,
        "known_unreferenced_entry_set_preserved":
        set(missing_references) == EXPECTED_UNREFERENCED_POOL_INDICES,
        "compact_operand_widths_unchanged": not crossings,
        "symbols_preserved": snapshot_symbols(rebuilt_symbols) == snapshot_symbols(symbols),
        "primary_and_duplicate_pool_identical": duplicate_pool == new_pool,
        "trailing_difference_count_preserved": len(blueprint.differences) == 38,
        "main_object_size_field_updated": struct.unpack_from(
            "<I", rebuilt, size_field
        )[0]
        == encode_object_size(new_payload_size),
        "noop_is_byte_identical": bool(patches) or rebuilt == data,
    }
    validation = {
        "format": "Summer Days Stage 8C stable-width variable repack validation",
        "schema_version": "8C",
        "mode": "variable CP932/EUDC pool; stable compact-operand widths",
        "source": {
            "file_name": source_path.name,
            "size_bytes": len(data),
            "sha256": source_hash,
        },
        "output": {
            "file_name": output_path.name,
            "size_bytes": len(rebuilt),
            "sha256": sha256_bytes(rebuilt),
        },
        "translation_file": translations_path.name if translations_path else None,
        "translation_source_sha256": (
            ((translation_document or {}).get("source") or {}).get("sha256")
        ),
        "encoding_profile": encoding_profile,
        "summary": {
            "patched_entry_count": len(patches),
            "old_pool_size": len(old_pool),
            "new_pool_size": len(new_pool),
            "pool_delta": pool_delta,
            "recognised_0x14_references": sum(old_reference_counts.values()),
            "relocated_0x14_references": len(relocations),
            "unchanged_code_size": len(new_code),
            "old_main_payload_size": old_payload_size,
            "new_main_payload_size": new_payload_size,
            "old_file_size": len(data),
            "new_file_size": len(rebuilt),
            "trailing_copy_difference_count": len(blueprint.differences),
            "boundary_filler_bytes": boundary["filler_bytes"],
            "parsed_pool_entries_after_repack": len(rebuilt_entries),
        },
        "layout": {
            "old_payload_end": pos(old_payload_end),
            "new_payload_end": pos(new_payload_end),
            "tail_source_start": pos(blueprint.source_start),
            "old_tail_start": pos(blueprint.tail_start),
            "new_tail_start": pos(new_payload_end),
            "new_duplicate_pool_start": pos(new_duplicate_pool_start),
            "main_record_encoded_size_field": pos(size_field),
        },
        "patched_entries": [
            {
                "pool_index": patch.pool_index,
                "old_offset": pos(entries[patch.pool_index].relative_offset),
                "new_offset": pos(old_to_new[entries[patch.pool_index].relative_offset]),
                "old_byte_length": len(patch.original_bytes),
                "new_byte_length": len(patch.translated_bytes),
                "original": patch.original,
                "translation": patch.translation,
            }
            for patch in patches
        ],
        "checks": check_map,
        "compact_boundary": boundary,
        "unreferenced_pool_indices": missing_references,
        "all_checks_pass": all(check_map.values()),
        "limitations": [
            "0x14 references use a non-overlapping verified-width scan",
            "the aggregate short-reference region must still fit below 0x8000",
            "text must be representable in the selected CP932 profile",
            "runtime validation in Summer Days is still required",
        ],
    }
    if not validation["all_checks_pass"]:
        failed = [name for name, value in check_map.items() if not value]
        raise VariableRepackError("validacao interna falhou: " + ", ".join(failed))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(rebuilt)
    validation["source_sha256_after_write"] = file_sha256(source_path)
    validation["output_sha256_after_write"] = file_sha256(output_path)
    validation["source_unmodified"] = validation["source_sha256_after_write"] == source_hash
    validation["written_hash_matches_memory"] = (
        validation["output_sha256_after_write"] == validation["output"]["sha256"]
    )
    validation["all_checks_pass"] = validation["all_checks_pass"] and all(
        (validation["source_unmodified"], validation["written_hash_matches_memory"])
    )
    write_json(validation_path, validation)
    return validation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Stage 8C: pool CP932/EUDC variavel com referencias 0x14 de largura estavel."
    )
    parser.add_argument("input", type=Path)
    subparsers = parser.add_subparsers(dest="command", required=True)
    roundtrip = subparsers.add_parser("roundtrip")
    roundtrip.add_argument("--output", type=Path, required=True)
    roundtrip.add_argument("--validation", type=Path, required=True)
    repack = subparsers.add_parser("repack")
    repack.add_argument("--translations", type=Path, required=True)
    repack.add_argument("--output", type=Path, required=True)
    repack.add_argument("--validation", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        validation = build_variable_repack(
            args.input,
            args.translations if args.command == "repack" else None,
            args.output,
            args.validation,
        )
        print(json.dumps(validation["summary"], ensure_ascii=False, indent=2))
        print(f"validacao: {'PASS' if validation['all_checks_pass'] else 'FAIL'}")
        return 0 if validation["all_checks_pass"] else 2
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        FormatError,
        VariableRepackError,
    ) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
