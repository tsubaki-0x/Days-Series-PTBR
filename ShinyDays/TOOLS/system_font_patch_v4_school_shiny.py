from __future__ import annotations

import os
import struct
import sys
import tempfile
import zlib
from pathlib import Path

# ============================================================
# School Days HQ / Shiny Days - System.GPK FONTDATA patcher
# ============================================================
#
# Fluxo automático:
#
#   ORIGINAL/System_original.GPK
#   SYSTEM/FONTDATA_ENG.DAT
#               ↓
#   OUTPUT/System.GPK
#
# Diferenças em relação ao patcher antigo:
#   - autodetecta o PIDX de School Days HQ e Shiny Days;
#   - aceita FONTDATA_ENG.DAT com tamanho diferente do original;
#   - reconstrói o PIDX e ajusta offsets quando o FONTDATA cresce/diminui;
#   - preserva byte-a-byte todos os outros payloads do System.GPK;
#   - preserva a mesma proteção XOR/codec do PIDX original;
#   - suporta FONTDATA RAW ou DFLT;
#   - só substitui OUTPUT/System.GPK depois de pós-validação completa.
#
# IMPORTANTE:
# O script NÃO precisa da pasta System extraída inteira. Ele modifica somente
# SYSTEM/FONTDATA_ENG.DAT dentro de ORIGINAL/System_original.GPK.

PIDX = b"STKFile0PIDX"
PACK = b"STKFile0PACKFILE"
TARGET_BASENAME = "FONTDATA_ENG.DAT"
UNICODE_TABLE_SIZE = 0x10000 * 4
GLYPH_PIXELS = 48 * 48

XOR_KEYS = [
    (
        "ORIGINAL_82",
        bytes.fromhex(
            "82 EE 1D B3 57 E9 2C C2 2F 54 7B 10 4C 9A 75 49"
        ),
    ),
    (
        "ALT_56",
        bytes.fromhex(
            "56 7C 1B 90 B6 FE 3F DB B6 06 79 EA CC 11 A0 4F"
        ),
    ),
    (
        "SHINY_F0",
        bytes.fromhex(
            "F0 D0 BC 05 54 AC 68 A9 F1 7C 8E 3D 64 0B F3 AA"
        ),
    ),
]

CODECS = ("zlib", "raw-deflate", "gzip")


def project_root() -> Path:
    script_dir = Path(__file__).resolve().parent
    if script_dir.name.upper() == "TOOLS":
        return script_dir.parent
    return script_dir


def xor_data(data: bytes, key: bytes) -> bytes:
    return bytes(
        b ^ key[i % len(key)]
        for i, b in enumerate(data)
    )


def decompress_bytes(data: bytes, codec: str) -> bytes:
    if codec == "zlib":
        return zlib.decompress(data)
    if codec == "raw-deflate":
        return zlib.decompress(data, -zlib.MAX_WBITS)
    if codec == "gzip":
        return zlib.decompress(data, zlib.MAX_WBITS | 16)
    raise ValueError(f"Codec desconhecido: {codec}")


def compress_bytes(data: bytes, codec: str, level: int = 9) -> bytes:
    if codec == "zlib":
        return zlib.compress(data, level)

    if codec == "raw-deflate":
        obj = zlib.compressobj(level, zlib.DEFLATED, -zlib.MAX_WBITS)
        return obj.compress(data) + obj.flush()

    if codec == "gzip":
        obj = zlib.compressobj(
            level,
            zlib.DEFLATED,
            zlib.MAX_WBITS | 16,
        )
        return obj.compress(data) + obj.flush()

    raise ValueError(f"Codec desconhecido: {codec}")


def looks_like_pidx(index: bytes) -> bool:
    """Validação curta para não aceitar uma descompressão acidental."""
    pos = 0
    checked = 0

    try:
        while checked < 3:
            if pos + 2 > len(index):
                return False

            name_len = struct.unpack_from("<H", index, pos)[0]
            if name_len == 0:
                return checked > 0
            if name_len > 32767:
                return False

            pos += 2
            nbytes = name_len * 2
            if pos + nbytes > len(index):
                return False

            name = index[pos:pos + nbytes].decode("utf-16-le")
            if not name or "\x00" in name:
                return False
            pos += nbytes

            fixed = 6 + 8 + 4 + 4 + 1
            if pos + fixed > len(index):
                return False

            pos += 6 + 8 + 4 + 4
            hlen = index[pos]
            pos += 1

            if pos + hlen > len(index):
                return False

            pos += hlen
            checked += 1

        return True

    except (UnicodeDecodeError, struct.error, ValueError):
        return False


def decode_pidx(encrypted: bytes):
    transforms = [("SEM_XOR", None), *XOR_KEYS]
    diagnostics = []

    for key_name, key in transforms:
        transformed = encrypted if key is None else xor_data(encrypted, key)

        if len(transformed) < 4:
            diagnostics.append(f"{key_name}: PIDX menor que 4 bytes")
            continue

        expected_size = struct.unpack_from("<I", transformed, 0)[0]
        payload = transformed[4:]
        diagnostics.append(
            f"{key_name}: início={transformed[:12].hex(' ').upper()}"
        )

        for codec in CODECS:
            try:
                index = decompress_bytes(payload, codec)
            except zlib.error:
                continue

            if len(index) != expected_size:
                continue
            if not looks_like_pidx(index):
                continue

            return index, {
                "key_name": key_name,
                "key": key,
                "codec": codec,
            }

    raise ValueError(
        "Não foi possível decodificar o PIDX da System.GPK.\n"
        "Foram testadas as chaves conhecidas de School Days HQ / Shiny Days "
        "e os codecs zlib/raw-deflate/gzip.\n"
        "Diagnóstico:\n  " + "\n  ".join(diagnostics)
    )


def encode_pidx(index: bytes, fmt: dict) -> bytes:
    compressed = compress_bytes(index, fmt["codec"], 9)
    plain = struct.pack("<I", len(index)) + compressed

    if fmt["key"] is None:
        return plain
    return xor_data(plain, fmt["key"])


def load_gpk(path: str | Path):
    path = Path(path)
    data = path.read_bytes()

    if len(data) < 32:
        raise ValueError("System.GPK pequeno demais.")

    footer = len(data) - 32

    if data[footer:footer + 12] != PIDX:
        raise ValueError("STKFile0PIDX não encontrado no footer.")
    if data[footer + 16:footer + 32] != PACK:
        raise ValueError("STKFile0PACKFILE não encontrado no footer.")

    pidx_size = struct.unpack_from("<I", data, footer + 12)[0]
    pidx_pos = footer - pidx_size

    if pidx_pos < 0 or pidx_pos > footer:
        raise ValueError("Posição do PIDX inválida.")

    encrypted = data[pidx_pos:footer]
    index, fmt = decode_pidx(encrypted)

    return data, index, fmt, pidx_pos


def parse_index(index: bytes):
    entries = []
    pos = 0

    while True:
        if pos + 2 > len(index):
            raise ValueError("Fim inesperado do PIDX.")

        name_len = struct.unpack_from("<H", index, pos)[0]
        if name_len == 0:
            return entries, index[pos:]

        pos += 2
        nbytes = name_len * 2

        if pos + nbytes > len(index):
            raise ValueError("Nome truncado no PIDX.")

        name_bytes = index[pos:pos + nbytes]
        name = name_bytes.decode("utf-16-le")
        pos += nbytes

        if pos + 6 + 8 + 4 + 4 + 1 > len(index):
            raise ValueError(f"Entrada truncada no PIDX: {name}")

        unknown6 = index[pos:pos + 6]
        pos += 6

        offset, size = struct.unpack_from("<II", index, pos)
        pos += 8

        flags = index[pos:pos + 4]
        pos += 4

        unc = struct.unpack_from("<I", index, pos)[0]
        pos += 4

        hlen = index[pos]
        pos += 1

        if pos + hlen > len(index):
            raise ValueError(f"Header truncado no PIDX: {name}")

        header = index[pos:pos + hlen]
        pos += hlen

        entries.append({
            "name": name,
            "name_bytes": name_bytes,
            "unknown6": unknown6,
            "offset": offset,
            "size": size,
            "flags": flags,
            "unc": unc,
            "hlen": hlen,
            "header": header,
        })


def build_index(entries: list[dict], terminator: bytes) -> bytes:
    out = bytearray()

    for e in entries:
        out.extend(struct.pack("<H", len(e["name_bytes"]) // 2))
        out.extend(e["name_bytes"])
        out.extend(e["unknown6"])
        out.extend(struct.pack("<II", e["offset"], e["size"]))
        out.extend(e["flags"])
        out.extend(struct.pack("<I", e["unc"]))
        out.extend(struct.pack("<B", e["hlen"]))
        out.extend(e["header"])

    out.extend(terminator if terminator else b"\x00\x00\x00\x00")
    return bytes(out)


def stored_stream(gpk: bytes, entry: dict) -> bytes:
    physical_len = entry["size"] - entry["hlen"]
    if physical_len < 0:
        raise ValueError(f"size < header_len em {entry['name']}")

    start = entry["offset"]
    end = start + physical_len
    payload = gpk[start:end]

    if len(payload) != physical_len:
        raise ValueError(f"Payload truncado em {entry['name']}")

    return entry["header"] + payload


def logical_data(gpk: bytes, entry: dict, *, return_codec: bool = False):
    stream = stored_stream(gpk, entry)

    if entry["flags"] == b"DFLT":
        failures = []

        for codec in CODECS:
            try:
                logical = decompress_bytes(stream, codec)
            except zlib.error as exc:
                failures.append(f"{codec}: {exc}")
                continue

            if len(logical) != entry["unc"]:
                failures.append(
                    f"{codec}: tamanho {len(logical)} != PIDX {entry['unc']}"
                )
                continue

            if return_codec:
                return logical, codec
            return logical

        raise ValueError(
            f"Falha ao descomprimir {entry['name']} ({'; '.join(failures)})"
        )

    if return_codec:
        return stream, None
    return stream


def find_font_entry(entries: list[dict]) -> dict:
    exact = [
        e for e in entries
        if e["name"].replace("\\", "/").upper()
        == "SYSTEM/FONTDATA_ENG.DAT"
    ]
    if len(exact) == 1:
        return exact[0]

    suffix = [
        e for e in entries
        if e["name"].replace("\\", "/").upper().endswith(
            "/" + TARGET_BASENAME
        )
        or e["name"].upper() == TARGET_BASENAME
    ]

    if len(suffix) == 1:
        return suffix[0]
    if not suffix:
        raise ValueError(
            f"{TARGET_BASENAME} não foi encontrado no PIDX da System.GPK."
        )

    raise ValueError(
        f"Mais de uma entrada {TARGET_BASENAME} encontrada: "
        + ", ".join(e["name"] for e in suffix)
    )


def validate_no_overlaps(entries: list[dict], pidx_pos: int):
    intervals = []

    for e in entries:
        physical_len = e["size"] - e["hlen"]
        if physical_len < 0:
            raise ValueError(f"size < header_len em {e['name']}")
        if physical_len == 0:
            continue

        start = e["offset"]
        end = start + physical_len

        if start < 0 or end > pidx_pos:
            raise ValueError(
                f"Payload fora da área de dados: {e['name']} "
                f"0x{start:X}..0x{end:X} (PIDX em 0x{pidx_pos:X})"
            )

        intervals.append((start, end, e["name"]))

    intervals.sort()

    for (a0, a1, an), (b0, b1, bn) in zip(intervals, intervals[1:]):
        if b0 < a1:
            raise ValueError(
                "Payloads sobrepostos no GPK original: "
                f"{an} 0x{a0:X}..0x{a1:X} / "
                f"{bn} 0x{b0:X}..0x{b1:X}"
            )


def _validate_fontdata_bytes(data: bytes) -> tuple[int, int]:
    """
    Valida a estrutura conhecida do FONTDATA:
      - tabela BMP de 0x10000 offsets uint32 LE;
      - offsets dentro da área de glifos;
      - blobs terminados por 0x00;
      - codec de glifos não ultrapassa 48x48 posições.

    Retorna (entradas não-zero, offsets únicos).
    """
    if len(data) < UNICODE_TABLE_SIZE:
        raise ValueError(
            f"FONTDATA pequeno demais: {len(data):,} bytes."
        )

    offsets = [
        struct.unpack_from("<I", data, cp * 4)[0]
        for cp in range(0x10000)
    ]

    nonzero = [o for o in offsets if o]
    if not nonzero:
        raise ValueError("FONTDATA não possui nenhum offset de glifo.")

    invalid = [
        o for o in nonzero
        if o < UNICODE_TABLE_SIZE or o >= len(data)
    ]
    if invalid:
        raise ValueError(
            f"FONTDATA possui offset fora do arquivo: 0x{invalid[0]:08X}."
        )

    unique = sorted(set(nonzero))

    for i, off in enumerate(unique):
        end = unique[i + 1] if i + 1 < len(unique) else len(data)
        blob = data[off:end]

        if not blob:
            raise ValueError(f"Glifo vazio em 0x{off:08X}.")

        pos = 0
        j = 0
        terminated = False

        while j < len(blob):
            token = blob[j]
            j += 1

            if token == 0:
                terminated = True
                break

            if token < 0x80:
                pos += token
            else:
                if j >= len(blob):
                    raise ValueError(
                        f"Literal truncado no glifo 0x{off:08X}."
                    )
                j += 1
                pos += 1

            if pos > GLYPH_PIXELS:
                raise ValueError(
                    f"Glifo 0x{off:08X} ultrapassa 48x48 pixels."
                )

        if not terminated:
            raise ValueError(f"Glifo 0x{off:08X} sem terminador 0x00.")

        if j != len(blob):
            raise ValueError(
                f"Glifo 0x{off:08X} possui {len(blob) - j} byte(s) "
                "após o terminador."
            )

    return len(nonzero), len(unique)


def normalize_fontdata(raw: bytes):
    """
    Remove apenas o trailer clássico do CRASSGUI (47 0D 0A) quando a versão
    sem esses três bytes é um FONTDATA estruturalmente válido.
    """
    candidates = [(raw, False)]

    if raw.endswith(b"G\r\n") and len(raw) > 3:
        candidates.insert(0, (raw[:-3], True))

    errors = []

    for candidate, stripped in candidates:
        try:
            stats = _validate_fontdata_bytes(candidate)
            return candidate, stripped, stats
        except ValueError as exc:
            errors.append(str(exc))

    raise ValueError(
        "FONTDATA_ENG.DAT substituto não passou na validação estrutural.\n"
        + "\n".join(f"  - {e}" for e in errors[:4])
    )


def game_label(fmt: dict) -> str:
    return {
        "ORIGINAL_82": "School Days HQ / formato ORIGINAL_82",
        "SHINY_F0": "Shiny Days / formato SHINY_F0",
        "ALT_56": "variante compatível ALT_56",
        "SEM_XOR": "variante sem XOR",
    }.get(fmt["key_name"], fmt["key_name"])


def clone_entry(e: dict) -> dict:
    return {
        "name": e["name"],
        "name_bytes": e["name_bytes"],
        "unknown6": e["unknown6"],
        "offset": e["offset"],
        "size": e["size"],
        "flags": e["flags"],
        "unc": e["unc"],
        "hlen": e["hlen"],
        "header": e["header"],
    }


def validate_generated(
    generated_path: Path,
    original_path: Path,
    replacement: bytes,
    target_name: str,
):
    print()
    print("========================================")
    print("PÓS-VALIDAÇÃO")
    print("========================================")

    original_gpk, original_index, original_fmt, _ = load_gpk(original_path)
    generated_gpk, generated_index, generated_fmt, _ = load_gpk(generated_path)

    original_entries, _ = parse_index(original_index)
    generated_entries, _ = parse_index(generated_index)

    if original_fmt["key_name"] != generated_fmt["key_name"]:
        raise ValueError(
            "Proteção XOR do PIDX mudou: "
            f"{original_fmt['key_name']} -> {generated_fmt['key_name']}"
        )

    if original_fmt["codec"] != generated_fmt["codec"]:
        raise ValueError(
            "Codec do PIDX mudou: "
            f"{original_fmt['codec']} -> {generated_fmt['codec']}"
        )

    if len(original_entries) != len(generated_entries):
        raise ValueError(
            "Quantidade de entradas mudou: "
            f"{len(original_entries)} -> {len(generated_entries)}"
        )

    original_by_name = {e["name"].casefold(): e for e in original_entries}
    generated_by_name = {e["name"].casefold(): e for e in generated_entries}

    if list(original_by_name) != list(generated_by_name):
        raise ValueError("Ordem ou nomes das entradas do PIDX mudaram.")

    target_key = target_name.casefold()
    checked_other = 0

    for key, old in original_by_name.items():
        new = generated_by_name[key]

        if key == target_key:
            logical = logical_data(generated_gpk, new)
            if logical != replacement:
                raise ValueError(
                    "FONTDATA dentro da System.GPK gerada não corresponde "
                    "byte-a-byte ao SYSTEM/FONTDATA_ENG.DAT usado."
                )
            continue

        # Metadados sem relação com posição devem permanecer idênticos.
        for field in ("name_bytes", "unknown6", "size", "flags", "unc", "hlen", "header"):
            if old[field] != new[field]:
                raise ValueError(
                    f"Metadado {field} mudou em recurso não alvo: {old['name']}"
                )

        # E o stream armazenado precisa ser exatamente o mesmo.
        if stored_stream(original_gpk, old) != stored_stream(generated_gpk, new):
            raise ValueError(
                f"Payload de recurso não alvo mudou: {old['name']}"
            )

        checked_other += 1

    # Valida novamente a estrutura do FONTDATA efetivamente extraído do GPK.
    generated_target = generated_by_name[target_key]
    font_stats = _validate_fontdata_bytes(
        logical_data(generated_gpk, generated_target)
    )

    print(f"PIDX/proteção:           OK ({generated_fmt['key_name']} / {generated_fmt['codec']})")
    print("FONTDATA dentro do GPK:  OK, byte-a-byte")
    print(f"Glifos FONTDATA:         {font_stats[0]:,} mapeados / {font_stats[1]:,} offsets únicos")
    print(f"Outros recursos:         {checked_other}/{len(original_entries) - 1} preservados byte-a-byte")
    print("RESULTADO: SYSTEM.GPK VÁLIDA")


def patch_system(
    original_path: str | Path,
    replacement_path: str | Path,
    output_path: str | Path,
):
    original_path = Path(original_path).resolve()
    replacement_path = Path(replacement_path).resolve()
    output_path = Path(output_path).resolve()

    if not original_path.is_file():
        raise FileNotFoundError(
            f"System original não encontrada:\n{original_path}"
        )

    if not replacement_path.is_file():
        raise FileNotFoundError(
            f"FONTDATA_ENG.DAT não encontrado:\n{replacement_path}"
        )

    if os.path.normcase(str(original_path)) == os.path.normcase(str(output_path)):
        raise ValueError(
            "A saída não pode sobrescrever diretamente System_original.GPK."
        )

    print("========================================")
    print("SYSTEM.GPK - FONTDATA PT-BR")
    print("School Days HQ / Shiny Days")
    print("========================================")
    print(f"System original: {original_path}")
    print(f"FONTDATA novo:   {replacement_path}")
    print(f"Saída:           {output_path}")
    print()

    print("Lendo System.GPK e detectando o formato...")
    original_gpk, original_index, fmt, pidx_pos = load_gpk(original_path)
    entries, terminator = parse_index(original_index)

    if not entries:
        raise ValueError("PIDX da System.GPK não possui entradas.")

    validate_no_overlaps(entries, pidx_pos)
    target = find_font_entry(entries)

    print(f"Formato detectado:       {game_label(fmt)}")
    print(f"PIDX:                    {fmt['key_name']} / {fmt['codec']}")
    print(f"Entradas no System.GPK:  {len(entries):,}")
    print(f"FONTDATA alvo:           {target['name']}")
    print(f"Flags:                   {target['flags']!r}")
    print(f"Tamanho original:        {target['size']:,} bytes lógicos/stream")
    print(f"Header len:              {target['hlen']}")

    print()
    print("Validando SYSTEM/FONTDATA_ENG.DAT...")
    replacement_raw = replacement_path.read_bytes()
    replacement, stripped, font_stats = normalize_fontdata(replacement_raw)

    if stripped:
        print("Trailer CRASSGUI 47 0D 0A removido automaticamente.")

    print(f"Tamanho FONTDATA novo:   {len(replacement):,} bytes")
    print(f"Glifos mapeados:         {font_stats[0]:,}")
    print(f"Offsets únicos:          {font_stats[1]:,}")

    old_stream = stored_stream(original_gpk, target)
    old_physical_len = target["size"] - target["hlen"]
    target_start = target["offset"]
    target_end = target_start + old_physical_len

    # Produz o novo stream do alvo no mesmo tipo de armazenamento do original.
    if target["flags"] == b"DFLT":
        _, entry_codec = logical_data(
            original_gpk,
            target,
            return_codec=True,
        )
        new_stream = compress_bytes(replacement, entry_codec, 9)
        new_unc = len(replacement)
        print(f"Codec FONTDATA DFLT:     {entry_codec}")
    else:
        new_stream = replacement

        # Em RAW, o header armazenado no PIDX também é prefixo lógico do arquivo.
        # Exigimos que o FONTDATA doador seja compatível com esse header.
        if target["hlen"] and new_stream[:target["hlen"]] != target["header"]:
            raise ValueError(
                "O header lógico do FONTDATA novo não corresponde ao "
                "header esperado por esta System.GPK.\n"
                f"Esperado: {target['header'].hex(' ').upper()}\n"
                f"Recebido: {new_stream[:target['hlen']].hex(' ').upper()}\n"
                "Não é seguro forçar a substituição entre formatos diferentes."
            )

        # RAW normalmente usa unc=0. Se o original usava size como unc,
        # mantemos essa convenção para o novo tamanho.
        if target["unc"] == target["size"]:
            new_unc = len(new_stream)
        else:
            new_unc = target["unc"]

    hlen = target["hlen"]
    if hlen > len(new_stream):
        raise ValueError(
            f"Novo FONTDATA menor que header_len ({len(new_stream)} < {hlen})."
        )

    new_header = new_stream[:hlen]
    new_payload = new_stream[hlen:]
    new_size = len(new_stream)
    delta = len(new_payload) - old_physical_len

    # Segurança: nenhum outro recurso pode começar/dar overlap dentro do alvo.
    for e in entries:
        if e is target:
            continue
        other_len = e["size"] - e["hlen"]
        if other_len <= 0:
            continue
        a0 = e["offset"]
        a1 = a0 + other_len
        if a0 < target_end and a1 > target_start:
            raise ValueError(
                "FONTDATA sobrepõe outro recurso no GPK original: "
                f"{e['name']}"
            )

    print()
    print("========================================")
    print("PLANO DE REBUILD")
    print("========================================")
    print(f"Payload físico antigo:  {old_physical_len:,} bytes")
    print(f"Payload físico novo:    {len(new_payload):,} bytes")
    print(f"Variação física:        {delta:+,} bytes")
    print("Outros payloads:        preservados byte-a-byte")
    print("Offsets posteriores:    recalculados automaticamente")
    print("PIDX:                   reconstruído no formato original")

    # Splice mínimo: preserva todos os bytes anteriores e posteriores ao
    # payload físico do FONTDATA. Só o alvo é substituído.
    data_area = (
        original_gpk[:target_start]
        + new_payload
        + original_gpk[target_end:pidx_pos]
    )

    new_entries = []
    target_key = target["name"].casefold()

    for e in entries:
        n = clone_entry(e)

        if e["name"].casefold() == target_key:
            n["size"] = new_size
            n["unc"] = new_unc
            n["header"] = new_header
        elif e["offset"] >= target_end:
            n["offset"] = e["offset"] + delta
        elif target_start < e["offset"] < target_end:
            raise ValueError(
                f"Offset inesperado dentro do FONTDATA: {e['name']}"
            )

        new_entries.append(n)

    new_index = build_index(new_entries, terminator)
    encrypted_pidx = encode_pidx(new_index, fmt)

    generated = bytearray(data_area)
    generated.extend(encrypted_pidx)
    generated.extend(PIDX)
    generated.extend(struct.pack("<I", len(encrypted_pidx)))
    generated.extend(PACK)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    fd, temp_name = tempfile.mkstemp(
        prefix="_System_font_patch_",
        suffix=".GPK",
        dir=str(output_path.parent),
    )
    os.close(fd)
    temp_path = Path(temp_name)

    try:
        temp_path.write_bytes(generated)

        validate_generated(
            temp_path,
            original_path,
            replacement,
            target["name"],
        )

        os.replace(temp_path, output_path)

    except Exception:
        try:
            if temp_path.exists():
                temp_path.unlink()
        finally:
            raise

    print()
    print("========================================")
    print("SYSTEM.GPK PT-BR GERADA COM SUCESSO")
    print("========================================")
    print(f"Jogo/formato: {game_label(fmt)}")
    print(f"Output:       {output_path}")
    print(f"Size:         {output_path.stat().st_size:,} bytes")
    print(f"FONTDATA:     {len(replacement):,} bytes")
    print()
    print(
        "O FONTDATA foi inserido com tamanho livre; o PIDX e os offsets "
        "foram reconstruídos e todos os demais recursos foram validados."
    )


def main():
    root = project_root()

    if len(sys.argv) == 1:
        original_gpk = root / "ORIGINAL" / "System_original.GPK"
        replacement_font = root / "SYSTEM" / "FONTDATA_ENG.DAT"
        output_gpk = root / "OUTPUT" / "System.GPK"

    elif len(sys.argv) == 4:
        original_gpk = Path(sys.argv[1])
        replacement_font = Path(sys.argv[2])
        output_gpk = Path(sys.argv[3])

    else:
        print(
            "Uso:\n"
            "  python system_font_patch_v4_school_shiny.py\n\n"
            "Modo automático:\n"
            "  ORIGINAL\\System_original.GPK\n"
            "  + SYSTEM\\FONTDATA_ENG.DAT\n"
            "  -> OUTPUT\\System.GPK\n\n"
            "Ou manualmente:\n"
            "  python system_font_patch_v4_school_shiny.py "
            "<System_original.GPK> <FONTDATA_ENG.DAT> <Output.GPK>"
        )
        sys.exit(1)

    try:
        patch_system(
            original_gpk,
            replacement_font,
            output_gpk,
        )

    except Exception as exc:
        print()
        print("ERRO:")
        print(exc)
        print()
        print(
            "A saída anterior, se existia, foi preservada. "
            "Nenhum System.GPK validado foi substituído."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()