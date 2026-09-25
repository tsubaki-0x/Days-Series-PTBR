#!/usr/bin/env python3
"""Ferramenta mínima e segura para arquivos DARC usados por Island Days.

Comandos:
  inspect <archive.arc> [--json out.json]
  extract <archive.arc> <output_dir>
  replace <archive.arc> <internal_path> <replacement> <output.arc>
  verify <archive.arc>

A ferramenta é somente leitura em relação ao .arc: nunca altera o arquivo-fonte.
"""
from __future__ import annotations

import argparse
import json
import struct
from dataclasses import dataclass, asdict
from pathlib import Path

MAGIC = b"darc"


@dataclass
class DarcHeader:
    endian: str
    header_size: int
    version: int
    file_size: int
    table_offset: int
    table_length: int
    data_offset: int
    entry_count: int


@dataclass
class DarcEntry:
    index: int
    path: str
    name: str
    is_dir: bool
    name_offset: int
    data_offset: int
    size_or_end: int
    parent_index: int | None


def _read_u16(data: bytes, off: int, endian: str) -> int:
    return struct.unpack_from(endian + "H", data, off)[0]


def _read_u32(data: bytes, off: int, endian: str) -> int:
    return struct.unpack_from(endian + "I", data, off)[0]


def parse_darc_bytes(data: bytes) -> tuple[bytes, DarcHeader, list[DarcEntry]]:
    if len(data) < 0x1C or data[:4] != MAGIC:
        raise ValueError("arquivo não é DARC válido (magic 'darc' ausente)")

    bom_le = struct.unpack_from("<H", data, 4)[0]
    if bom_le == 0xFEFF:
        endian = "<"
    elif bom_le == 0xFFFE:
        endian = ">"
    else:
        raise ValueError(f"BOM DARC desconhecido: 0x{bom_le:04X}")

    header_size = _read_u16(data, 6, endian)
    version = _read_u32(data, 8, endian)
    file_size = _read_u32(data, 12, endian)
    table_offset = _read_u32(data, 16, endian)
    table_length = _read_u32(data, 20, endian)
    data_offset = _read_u32(data, 24, endian)

    if table_offset + 12 > len(data):
        raise ValueError("tabela DARC fora do arquivo")

    root_word, root_parent, entry_count = struct.unpack_from(
        endian + "III", data, table_offset
    )
    if (root_word >> 24) == 0:
        raise ValueError("entrada raiz DARC não é diretório")
    if entry_count <= 0 or table_offset + entry_count * 12 > len(data):
        raise ValueError("contagem de entradas DARC inválida")

    names_base = table_offset + entry_count * 12

    def read_name(name_offset: int) -> str:
        pos = names_base + name_offset
        if pos < names_base or pos >= len(data):
            raise ValueError(f"offset de nome inválido: 0x{name_offset:X}")
        chars: list[str] = []
        while pos + 1 < len(data):
            code = _read_u16(data, pos, endian)
            pos += 2
            if code == 0:
                return "".join(chars)
            chars.append(chr(code))
        raise ValueError("nome DARC sem terminador UTF-16")

    raw_entries: list[dict] = []
    for i in range(entry_count):
        word, off, size_or_end = struct.unpack_from(
            endian + "III", data, table_offset + i * 12
        )
        is_dir = bool(word >> 24)
        name_offset = word & 0x00FFFFFF
        raw_entries.append(
            {
                "index": i,
                "name": read_name(name_offset),
                "is_dir": is_dir,
                "name_offset": name_offset,
                "data_offset": off,
                "size_or_end": size_or_end,
            }
        )

    entries: list[DarcEntry] = []
    stack: list[tuple[int, int, str]] = [(0, raw_entries[0]["size_or_end"], "")]

    for i, raw in enumerate(raw_entries):
        if i == 0:
            entries.append(
                DarcEntry(i, "", raw["name"], True, raw["name_offset"], raw["data_offset"], raw["size_or_end"], None)
            )
            continue

        while stack and i >= stack[-1][1]:
            stack.pop()
        parent_index = stack[-1][0] if stack else None
        parent_path = stack[-1][2] if stack else ""
        name = raw["name"]
        path_text = (parent_path + "/" + name).strip("/")
        if path_text == ".":
            path_text = ""
        elif path_text.startswith("./"):
            path_text = path_text[2:]

        entry = DarcEntry(
            i,
            path_text,
            name,
            raw["is_dir"],
            raw["name_offset"],
            raw["data_offset"],
            raw["size_or_end"],
            parent_index,
        )
        entries.append(entry)
        if entry.is_dir:
            stack.append((i, entry.size_or_end, entry.path))

    header = DarcHeader(
        endian="little" if endian == "<" else "big",
        header_size=header_size,
        version=version,
        file_size=file_size,
        table_offset=table_offset,
        table_length=table_length,
        data_offset=data_offset,
        entry_count=entry_count,
    )
    return data, header, entries


def parse_darc(path: Path) -> tuple[bytes, DarcHeader, list[DarcEntry]]:
    return parse_darc_bytes(path.read_bytes())


def validate(path: Path) -> list[str]:
    data, header, entries = parse_darc(path)
    errors: list[str] = []
    if header.file_size != len(data):
        errors.append(f"header file_size={header.file_size} != tamanho real={len(data)}")
    if header.header_size != 0x1C:
        errors.append(f"header_size inesperado: 0x{header.header_size:X}")
    if header.data_offset > len(data):
        errors.append("data_offset fora do arquivo")

    for e in entries:
        if e.is_dir:
            if e.size_or_end <= e.index or e.size_or_end > len(entries):
                errors.append(f"diretório {e.path or '/'} possui índice final inválido {e.size_or_end}")
        else:
            end = e.data_offset + e.size_or_end
            if e.data_offset < header.data_offset:
                errors.append(f"arquivo {e.path} começa antes da área de dados")
            if end > len(data):
                errors.append(f"arquivo {e.path} ultrapassa o fim do DARC")
    return errors


def inspect_cmd(path: Path, json_out: Path | None) -> int:
    data, header, entries = parse_darc(path)
    payload = {
        "archive": str(path),
        "header": asdict(header),
        "actual_size": len(data),
        "entries": [asdict(e) for e in entries],
    }
    if json_out:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[PASS] Inventário JSON: {json_out}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def extract_cmd(path: Path, out_dir: Path) -> int:
    data, header, entries = parse_darc(path)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for e in entries:
        if e.is_dir or not e.path:
            continue
        dst = out_dir / Path(e.path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data[e.data_offset : e.data_offset + e.size_or_end])
        written += 1
    print(f"[PASS] {written} arquivo(s) extraído(s) de {path.name} para {out_dir}")
    return 0


def replace_cmd(path: Path, internal_path: str, replacement: Path, output: Path) -> int:
    """Cria uma cópia DARC com um arquivo interno substituído pelo mesmo tamanho."""
    data, _, entries = parse_darc(path)
    target = next((e for e in entries if not e.is_dir and e.path == internal_path), None)
    if target is None:
        raise ValueError(f"recurso interno não encontrado: {internal_path}")
    new_data = replacement.read_bytes()
    if len(new_data) != target.size_or_end:
        raise ValueError(
            f"tamanho incompatível para {internal_path}: esperado {target.size_or_end}, recebido {len(new_data)}"
        )
    out = bytearray(data)
    start = target.data_offset
    out[start:start + target.size_or_end] = new_data
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(out)
    errors = validate(output)
    if errors:
        output.unlink(missing_ok=True)
        raise ValueError("DARC de saída inválido: " + "; ".join(errors))
    print(f"[PASS] DARC gerado: {output}")
    print(f"[PASS] {internal_path} substituído com tamanho preservado ({len(new_data)} bytes).")
    return 0

def verify_cmd(path: Path) -> int:
    errors = validate(path)
    if errors:
        for err in errors:
            print(f"[FAIL] {err}")
        return 1
    _, header, entries = parse_darc(path)
    files = sum(not e.is_dir for e in entries)
    dirs = sum(e.is_dir for e in entries)
    print(f"[PASS] DARC válido: {path.name}")
    print(f"[INFO] entradas={len(entries)} arquivos={files} diretórios={dirs} data_offset=0x{header.data_offset:X}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Inspeciona/extrai DARC sem alterar o arquivo original.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("inspect")
    p.add_argument("archive", type=Path)
    p.add_argument("--json", dest="json_out", type=Path)

    p = sub.add_parser("extract")
    p.add_argument("archive", type=Path)
    p.add_argument("output_dir", type=Path)

    p = sub.add_parser("replace")
    p.add_argument("archive", type=Path)
    p.add_argument("internal_path")
    p.add_argument("replacement", type=Path)
    p.add_argument("output", type=Path)

    p = sub.add_parser("verify")
    p.add_argument("archive", type=Path)

    args = ap.parse_args()
    try:
        if args.cmd == "inspect":
            return inspect_cmd(args.archive, args.json_out)
        if args.cmd == "extract":
            return extract_cmd(args.archive, args.output_dir)
        if args.cmd == "replace":
            return replace_cmd(args.archive, args.internal_path, args.replacement, args.output)
        if args.cmd == "verify":
            return verify_cmd(args.archive)
    except (OSError, ValueError, struct.error) as exc:
        print(f"[FAIL] {exc}")
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
