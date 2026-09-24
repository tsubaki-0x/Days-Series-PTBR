#!/usr/bin/env python3
"""Extract and validate the Summer Days main.rsx string pool.

The tool is intentionally read-only: it never modifies the input container.
It locates CrUAVMScript payloads, selects the largest valid script (main.rsx in
the analysed Summer Days build), exports its NUL-terminated CP932 pool, and
performs a conservative byte scan for compact 0x14 string references.

This is an extractor/validator, not a repacker.  The byte scan is useful for
evidence and coverage, but it is not a complete VM disassembler.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


SCRIPT_SIGNATURE = b"\xff\xff\x01\x00\x0c\x00CrUAVMScript\x02\x00\x19"
SCRIPT_SIGNATURE_OFFSET = 8
CODE_SIZE_OFFSET_IN_PAYLOAD = 54
CODE_START_OFFSET_IN_PAYLOAD = 58


class FormatError(RuntimeError):
    """Raised when the input does not satisfy the expected binary structure."""


@dataclass(frozen=True)
class ScriptLayout:
    payload_start: int
    code_size_field: int
    code_start: int
    code_size: int
    code_end: int
    pool_size_field: int
    pool_start: int
    pool_size: int
    pool_end: int
    string_count: int

    def as_dict(self) -> dict[str, Any]:
        def pos(value: int) -> dict[str, Any]:
            return {"decimal": value, "hex": f"0x{value:X}"}

        return {
            "payload_start": pos(self.payload_start),
            "code_size_field": pos(self.code_size_field),
            "code_start": pos(self.code_start),
            "code_size": self.code_size,
            "code_end_exclusive": pos(self.code_end),
            "pool_size_field": pos(self.pool_size_field),
            "pool_start": pos(self.pool_start),
            "pool_size": self.pool_size,
            "pool_end_exclusive": pos(self.pool_end),
            "string_count": self.string_count,
        }


@dataclass(frozen=True)
class PoolEntry:
    index: int
    relative_offset: int
    absolute_offset: int
    raw: bytes
    text: str


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def u32le(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise FormatError(f"uint32 fora do arquivo em 0x{offset:X}")
    return struct.unpack_from("<I", data, offset)[0]


def split_pool(pool: bytes, absolute_start: int) -> list[PoolEntry]:
    entries: list[PoolEntry] = []
    cursor = 0
    index = 0
    while cursor < len(pool):
        terminator = pool.find(b"\x00", cursor)
        if terminator < 0:
            raise FormatError(
                f"pool sem NUL final; entrada {index} inicia em +0x{cursor:X}"
            )
        raw = pool[cursor:terminator]
        try:
            text = raw.decode("cp932", errors="strict")
        except UnicodeDecodeError as exc:
            raise FormatError(
                f"CP932 invalido na entrada {index}, +0x{cursor:X}: {exc}"
            ) from exc
        if text.encode("cp932", errors="strict") != raw:
            raise FormatError(
                f"round-trip CP932 falhou na entrada {index}, +0x{cursor:X}"
            )
        entries.append(
            PoolEntry(
                index=index,
                relative_offset=cursor,
                absolute_offset=absolute_start + cursor,
                raw=raw,
                text=text,
            )
        )
        index += 1
        cursor = terminator + 1
    return entries


def discover_scripts(data: bytes) -> list[ScriptLayout]:
    """Locate structurally valid CrUAVMScript payloads.

    The format places the class declaration eight bytes after the payload
    start.  The code size then appears at payload +54, followed by the code,
    the pool size, and the NUL-terminated CP932 pool.
    """

    scripts: list[ScriptLayout] = []
    search_from = 0
    while True:
        signature_at = data.find(SCRIPT_SIGNATURE, search_from)
        if signature_at < 0:
            break
        search_from = signature_at + 1
        payload_start = signature_at - SCRIPT_SIGNATURE_OFFSET
        if payload_start < 0:
            continue
        code_size_field = payload_start + CODE_SIZE_OFFSET_IN_PAYLOAD
        try:
            code_size = u32le(data, code_size_field)
        except FormatError:
            continue
        code_start = payload_start + CODE_START_OFFSET_IN_PAYLOAD
        code_end = code_start + code_size
        pool_size_field = code_end
        if pool_size_field + 4 > len(data):
            continue
        pool_size = u32le(data, pool_size_field)
        pool_start = pool_size_field + 4
        pool_end = pool_start + pool_size
        if code_size == 0 or pool_size == 0 or pool_end > len(data):
            continue
        try:
            entries = split_pool(data[pool_start:pool_end], pool_start)
        except FormatError:
            continue
        scripts.append(
            ScriptLayout(
                payload_start=payload_start,
                code_size_field=code_size_field,
                code_start=code_start,
                code_size=code_size,
                code_end=code_end,
                pool_size_field=pool_size_field,
                pool_start=pool_start,
                pool_size=pool_size,
                pool_end=pool_end,
                string_count=len(entries),
            )
        )
    return scripts


def select_main_script(scripts: list[ScriptLayout]) -> ScriptLayout:
    if not scripts:
        raise FormatError("nenhum CrUAVMScript valido encontrado")
    # In the analysed build libages.rsx and main.rsx share the same class.
    # main.rsx is unambiguously the largest valid script and string pool.
    return max(scripts, key=lambda item: (item.code_size, item.pool_size))


def decode_compact_operand(code: bytes, opcode_index: int) -> tuple[int, int, bytes]:
    """Decode the operand following a candidate 0x14 opcode.

    Values below 0x8000 use one little-endian uint16.  Larger values use two
    uint16 words: (w0 & 0x7fff) | (w1 << 15).
    """

    operand_at = opcode_index + 1
    if operand_at + 2 > len(code):
        raise FormatError("operando compacto truncado")
    w0 = struct.unpack_from("<H", code, operand_at)[0]
    if w0 < 0x8000:
        raw = code[operand_at : operand_at + 2]
        return w0, 2, raw
    if operand_at + 4 > len(code):
        raise FormatError("operando compacto longo truncado")
    w1 = struct.unpack_from("<H", code, operand_at + 2)[0]
    raw = code[operand_at : operand_at + 4]
    return (w0 & 0x7FFF) | (w1 << 15), 4, raw


def encode_compact_operand(value: int) -> bytes:
    if value < 0:
        raise ValueError("offset compacto nao pode ser negativo")
    if value < 0x8000:
        return struct.pack("<H", value)
    low = (value & 0x7FFF) | 0x8000
    high = value >> 15
    if high > 0xFFFF:
        raise ValueError("offset excede o formato compacto de dois words")
    return struct.pack("<HH", low, high)


def scan_reference_candidates(
    code: bytes,
    layout: ScriptLayout,
    valid_offsets: set[int],
    retained_offsets: set[int] | None = None,
) -> tuple[dict[str, Any], Counter[int], dict[int, list[dict[str, Any]]]]:
    """Conservatively scan every byte for 0x14 + compact pool offset.

    This does not claim instruction-boundary correctness.  It records exact
    numeric resolutions and explicitly labels them as candidates.
    """

    counts: Counter[int] = Counter()
    retained: dict[int, list[dict[str, Any]]] = defaultdict(list)
    short = 0
    long = 0
    for index, opcode in enumerate(code):
        if opcode != 0x14:
            continue
        try:
            value, width, raw = decode_compact_operand(code, index)
        except FormatError:
            continue
        if value not in valid_offsets:
            continue
        counts[value] += 1
        if width == 2:
            short += 1
        else:
            long += 1
        if retained_offsets is not None and value in retained_offsets:
            absolute_opcode = layout.code_start + index
            retained[value].append(
                {
                    "opcode_offset": {
                        "decimal": absolute_opcode,
                        "hex": f"0x{absolute_opcode:X}",
                    },
                    "code_relative_offset": {
                        "decimal": index,
                        "hex": f"0x{index:X}",
                    },
                    "operand_width": width,
                    "operand_hex": raw.hex(" "),
                    "decoded_pool_relative_offset": value,
                }
            )
    summary = {
        "method": "byte scan; not an instruction-boundary disassembly",
        "opcode_candidate": "0x14",
        "short_operand_matches": short,
        "long_operand_matches": long,
        "total_matches": short + long,
        "distinct_string_offsets_referenced": len(counts),
    }
    return summary, counts, retained


def has_japanese(text: str) -> bool:
    return any(
        "\u3040" <= char <= "\u30ff"
        or "\u3400" <= char <= "\u4dbf"
        or "\u4e00" <= char <= "\u9fff"
        or "\uff66" <= char <= "\uff9f"
        for char in text
    )


def looks_like_path(text: str) -> bool:
    lowered = text.lower()
    common_extensions = (
        ".xml",
        ".rsh",
        ".wav",
        ".ogg",
        ".wmv",
        ".png",
        ".bmp",
        ".tga",
    )
    return ("/" in text or "\\" in text) and any(
        ext in lowered for ext in common_extensions
    )


def input_metadata(path: Path, data: bytes) -> dict[str, Any]:
    return {
        "file_name": path.name,
        "size_bytes": len(data),
        "sha256": sha256_bytes(data),
        "modified": False,
    }


def load_main(path: Path) -> tuple[bytes, list[ScriptLayout], ScriptLayout, list[PoolEntry]]:
    data = path.read_bytes()
    scripts = discover_scripts(data)
    main = select_main_script(scripts)
    entries = split_pool(data[main.pool_start : main.pool_end], main.pool_start)
    return data, scripts, main, entries


def build_extract_document(
    path: Path,
    data: bytes,
    scripts: list[ScriptLayout],
    main: ScriptLayout,
    entries: list[PoolEntry],
) -> dict[str, Any]:
    code = data[main.code_start : main.code_end]
    offsets = {entry.relative_offset for entry in entries}
    scan, ref_counts, _ = scan_reference_candidates(code, main, offsets)
    strings = []
    for entry in entries:
        japanese = has_japanese(entry.text)
        path_like = looks_like_path(entry.text)
        strings.append(
            {
                "index": entry.index,
                "stable_id": (
                    f"main.rsx:{entry.index}:{entry.relative_offset:08X}:"
                    f"{sha256_bytes(entry.raw)[:16]}"
                ),
                "relative_offset": {
                    "decimal": entry.relative_offset,
                    "hex": f"0x{entry.relative_offset:X}",
                },
                "absolute_offset": {
                    "decimal": entry.absolute_offset,
                    "hex": f"0x{entry.absolute_offset:X}",
                },
                "byte_length": len(entry.raw),
                "original_bytes_hex": entry.raw.hex(),
                "original": entry.text,
                "translation": None,
                "flags": {
                    "has_japanese": japanese,
                    "has_internal_lf": "\n" in entry.text,
                    "is_empty": not entry.raw,
                    "looks_like_path": path_like,
                    "probable_localization_text": japanese and not path_like,
                },
                "candidate_0x14_reference_count": ref_counts[entry.relative_offset],
            }
        )
    pool = data[main.pool_start : main.pool_end]
    return {
        "format": "Summer Days CrUAVMScript string pool",
        "schema_version": 1,
        "mode": "read-only extraction",
        "warnings": [
            "0x14 references are byte-scan candidates, not full disassembly.",
            "Do not rebuild variable-length translations from this file yet.",
            "translation is intentionally null in every exported entry.",
        ],
        "source": input_metadata(path, data),
        "discovered_scripts": [item.as_dict() for item in scripts],
        "selected_script": {"selection_rule": "largest valid CrUAVMScript", **main.as_dict()},
        "pool": {
            "encoding": "CP932",
            "terminator_hex": "00",
            "internal_line_break_hex": "0A",
            "sha256": sha256_bytes(pool),
            "strict_decode": True,
            "round_trip_exact": True,
            "entry_count": len(entries),
            "japanese_entry_count": sum(has_japanese(item.text) for item in entries),
        },
        "reference_candidate_scan": scan,
        "strings": strings,
    }


def load_samples(path: Path) -> list[dict[str, Any]]:
    content = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(content, dict) and "dialogues" in content:
        content = content["dialogues"]
    if not isinstance(content, list):
        raise FormatError("arquivo de amostras deve conter uma lista JSON")
    return content


def decimal_value(value: Any) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, dict) and isinstance(value.get("decimal"), int):
        return value["decimal"]
    raise FormatError(f"valor de offset invalido: {value!r}")


def expected_opcode_offsets(sample: dict[str, Any]) -> list[int]:
    possible = sample.get("possible_opcode") or {}
    references = possible.get("references") or []
    result = []
    for reference in references:
        if "opcode_offset" in reference:
            result.append(decimal_value(reference["opcode_offset"]))
    return result


def verify_samples_document(
    source: Path,
    data: bytes,
    main: ScriptLayout,
    entries: list[PoolEntry],
    samples_path: Path,
    samples: list[dict[str, Any]],
) -> dict[str, Any]:
    by_index = {entry.index: entry for entry in entries}
    sample_offsets = {
        decimal_value(sample["pool_relative_offset"])
        for sample in samples
        if "pool_relative_offset" in sample
    }
    scan, _, retained = scan_reference_candidates(
        data[main.code_start : main.code_end],
        main,
        {entry.relative_offset for entry in entries},
        sample_offsets,
    )
    results = []
    for order, sample in enumerate(samples):
        entry_index = int(sample["pool_entry_index"])
        relative = decimal_value(sample["pool_relative_offset"])
        expected_text = sample.get("text")
        entry = by_index.get(entry_index)
        found = retained.get(relative, [])
        found_absolute = {item["opcode_offset"]["decimal"] for item in found}
        expected_absolute = expected_opcode_offsets(sample)
        entry_exists = entry is not None
        offset_matches = entry_exists and entry.relative_offset == relative
        text_matches = entry_exists and entry.text == expected_text
        expected_refs_match = all(item in found_absolute for item in expected_absolute)
        pass_value = (
            entry_exists
            and offset_matches
            and text_matches
            and bool(found)
            and expected_refs_match
        )
        results.append(
            {
                "sample_order": order,
                "pool_entry_index": entry_index,
                "pool_relative_offset": relative,
                "text": expected_text,
                "expected_operand_hex": encode_compact_operand(relative).hex(" "),
                "candidate_references_found": found,
                "expected_opcode_offsets": [
                    {"decimal": item, "hex": f"0x{item:X}"}
                    for item in expected_absolute
                ],
                "checks": {
                    "entry_exists": entry_exists,
                    "offset_matches": offset_matches,
                    "text_matches_cp932_pool": text_matches,
                    "at_least_one_exact_numeric_reference": bool(found),
                    "reported_reference_offsets_present": expected_refs_match,
                },
                "status": "PASS" if pass_value else "FAIL",
            }
        )
    return {
        "format": "Summer Days main.rsx reference validation",
        "schema_version": 1,
        "source": input_metadata(source, data),
        "samples_file": samples_path.name,
        "selected_script": main.as_dict(),
        "scan": scan,
        "sample_count": len(results),
        "pass_count": sum(item["status"] == "PASS" for item in results),
        "fail_count": sum(item["status"] == "FAIL" for item in results),
        "all_pass": all(item["status"] == "PASS" for item in results),
        "samples": results,
        "caution": (
            "Numeric 0x14 resolutions are confirmed; opcode semantics remain "
            "likely until instruction boundaries are fully disassembled."
        ),
    }


def write_json(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def print_layouts(scripts: Iterable[ScriptLayout], selected: ScriptLayout) -> None:
    for index, item in enumerate(scripts):
        marker = " [main selecionado]" if item == selected else ""
        print(
            f"script {index}: payload=0x{item.payload_start:X}, "
            f"code={item.code_size}, pool={item.pool_size}, "
            f"strings={item.string_count}{marker}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extrai e valida o string pool CP932 de main.rsx em rUGP.rio."
    )
    parser.add_argument("input", type=Path, help="rUGP.rio ou payload contendo CrUAVMScript")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("inspect", help="mostra os scripts detectados sem gravar arquivos")

    extract = subparsers.add_parser("extract", help="exporta o pool completo para JSON")
    extract.add_argument("--output", type=Path, required=True, help="JSON de saida")
    extract.add_argument("--raw-pool", type=Path, help="copia binaria exata do pool")

    verify = subparsers.add_parser("verify", help="valida amostras e referencias 0x14")
    verify.add_argument("--samples", type=Path, required=True, help="amostras JSON")
    verify.add_argument("--output", type=Path, required=True, help="relatorio JSON")
    return parser


def main_cli(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        data, scripts, main, entries = load_main(args.input)
        if args.command == "inspect":
            print(f"source: {args.input.name}")
            print(f"size: {len(data)}")
            print(f"sha256: {sha256_bytes(data)}")
            print_layouts(scripts, main)
            return 0
        if args.command == "extract":
            document = build_extract_document(args.input, data, scripts, main, entries)
            write_json(args.output, document)
            if args.raw_pool:
                args.raw_pool.parent.mkdir(parents=True, exist_ok=True)
                args.raw_pool.write_bytes(data[main.pool_start : main.pool_end])
            print_layouts(scripts, main)
            print(f"JSON: {args.output}")
            if args.raw_pool:
                print(f"pool binario: {args.raw_pool}")
            return 0
        if args.command == "verify":
            samples = load_samples(args.samples)
            document = verify_samples_document(
                args.input, data, main, entries, args.samples, samples
            )
            write_json(args.output, document)
            print(
                f"amostras: {document['pass_count']}/{document['sample_count']} PASS; "
                f"falhas: {document['fail_count']}"
            )
            print(f"relatorio: {args.output}")
            return 0 if document["all_pass"] else 2
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, FormatError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main_cli())
