#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Shiny Days / School Days STK GPK - XOR key finder
=================================================

Procura automaticamente uma chave XOR repetitiva de 16 bytes usada para
proteger o PIDX de um GPK STKFile0.

Estratégia:
1. Lê o PIDX criptografado do GPK original.
2. Percorre binários do jogo (.exe/.dll/.ax/.ocx/.asi/.bin).
3. Trata cada janela de 16 bytes como possível chave.
4. Testa todas as 16 rotações da janela.
5. Usa o cabeçalho zlib esperado depois dos 4 bytes de tamanho para filtrar.
6. Tenta descompactar o PIDX inteiro.
7. Valida tamanho descompactado e estrutura básica do índice.

Uso:
    python find_shiny_xor_key.py "C:\\Games\\Shiny Days" "C:\\...\Script_original.GPK"

Opcional:
    python find_shiny_xor_key.py "<PASTA_JOGO>" "<GPK>" --all

--all:
    varre também outros arquivos binários (até 256 MiB cada), não só módulos
    executáveis comuns.

O script é somente leitura: não altera nenhum arquivo.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import zlib
from pathlib import Path

PIDX = b"STKFile0PIDX"
PACK = b"STKFile0PACKFILE"

DEFAULT_EXTS = {
    ".exe", ".dll", ".ax", ".ocx", ".asi", ".bin",
}

MAX_FILE_SIZE = 256 * 1024 * 1024
KEY_LEN = 16


def read_encrypted_pidx(gpk_path: Path) -> bytes:
    data = gpk_path.read_bytes()

    if len(data) < 32:
        raise ValueError("GPK pequeno demais.")

    footer = len(data) - 32

    if data[footer:footer + 12] != PIDX:
        raise ValueError("STKFile0PIDX não encontrado no footer.")

    pidx_size = struct.unpack_from("<I", data, footer + 12)[0]

    if data[footer + 16:footer + 32] != PACK:
        raise ValueError("STKFile0PACKFILE não encontrado no footer.")

    pidx_pos = footer - pidx_size
    if pidx_pos < 0:
        raise ValueError("Posição do PIDX inválida.")

    enc = data[pidx_pos:footer]
    if len(enc) < 8:
        raise ValueError("PIDX criptografado pequeno demais.")

    return enc


def xor_with_key(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def rotate_key(key: bytes, shift: int) -> bytes:
    shift %= len(key)
    return key[shift:] + key[:shift]


def looks_like_zlib_header(a: int, b: int) -> bool:
    # RFC 1950: CM=8, CINFO<=7, header divisible by 31
    if (a & 0x0F) != 8:
        return False
    if (a >> 4) > 7:
        return False
    return ((a << 8) | b) % 31 == 0


def validate_index_shape(index: bytes) -> bool:
    """
    Validação leve do começo do PIDX.
    Não precisa parsear o arquivo inteiro para confirmar a chave.
    """
    if len(index) < 16:
        return False

    pos = 0
    seen = 0

    try:
        while seen < 8:
            if pos + 2 > len(index):
                return False

            name_len = struct.unpack_from("<H", index, pos)[0]

            if name_len == 0:
                return seen > 0

            if name_len > 1024:
                return False

            pos += 2
            nbytes = name_len * 2

            if pos + nbytes > len(index):
                return False

            raw_name = index[pos:pos + nbytes]
            name = raw_name.decode("utf-16-le")
            if not name or any(ord(c) < 0x20 and c not in "\t\r\n" for c in name):
                return False

            pos += nbytes

            # unknown6 + offset/size + flags + unc + hlen
            if pos + 6 + 8 + 4 + 4 + 1 > len(index):
                return False

            pos += 6 + 8 + 4 + 4
            hlen = index[pos]
            pos += 1

            if pos + hlen > len(index):
                return False

            pos += hlen
            seen += 1

        return True

    except (UnicodeDecodeError, struct.error):
        return False


def try_key(enc: bytes, key: bytes):
    # Filtro extremamente barato: após os 4 bytes de tamanho vem o zlib stream.
    if len(enc) < 6:
        return None

    d4 = enc[4] ^ key[4]
    d5 = enc[5] ^ key[5]

    if not looks_like_zlib_header(d4, d5):
        return None

    dec = xor_with_key(enc, key)

    if len(dec) < 6:
        return None

    expected = struct.unpack_from("<I", dec, 0)[0]

    # Sanidade: um PIDX descompactado de Script.GPK deve ser razoável.
    if expected < 16 or expected > 512 * 1024 * 1024:
        return None

    try:
        index = zlib.decompress(dec[4:])
    except zlib.error:
        return None

    if len(index) != expected:
        return None

    if not validate_index_shape(index):
        return None

    return {
        "expected": expected,
        "index_len": len(index),
        "zlib_header": dec[4:6],
        "first_index_bytes": index[:32],
    }


def iter_candidate_files(root: Path, scan_all: bool):
    for base, dirs, files in os.walk(root):
        # evita pastas obviamente irrelevantes/imensas se existirem
        dirs[:] = [d for d in dirs if d.lower() not in {
            "save", "saves", "screenshots", "logs", "cache"
        }]

        for fn in files:
            p = Path(base) / fn

            try:
                size = p.stat().st_size
            except OSError:
                continue

            if size < KEY_LEN or size > MAX_FILE_SIZE:
                continue

            if not scan_all and p.suffix.lower() not in DEFAULT_EXTS:
                continue

            yield p


def format_key(key: bytes) -> str:
    return " ".join(f"{b:02X}" for b in key)


def scan_file(path: Path, enc: bytes):
    try:
        data = path.read_bytes()
    except OSError:
        return []

    hits = []

    # Pré-filtro baseado nos bytes 4/5 do zlib depois do XOR.
    # Para uma janela candidata em 'off' e rotação 'rot':
    # key[4] e key[5] precisam transformar enc[4:6] em um cabeçalho zlib válido.
    valid_second = []
    for flg in range(256):
        if looks_like_zlib_header(0x78, flg):
            valid_second.append(flg)

    need_k4 = enc[4] ^ 0x78
    need_k5_set = {enc[5] ^ flg for flg in valid_second}

    n = len(data)
    if n < KEY_LEN:
        return hits

    for off in range(0, n - KEY_LEN + 1):
        raw = data[off:off + KEY_LEN]

        # Testa rotações. Faz o filtro k[4]/k[5] antes da descompressão.
        for rot in range(KEY_LEN):
            key = rotate_key(raw, rot)

            if key[4] != need_k4 or key[5] not in need_k5_set:
                continue

            result = try_key(enc, key)
            if result is not None:
                hits.append((off, rot, key, result))

    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game_dir", type=Path, help="Pasta de instalação do Shiny Days")
    ap.add_argument("gpk", type=Path, help="Script_original.GPK")
    ap.add_argument(
        "--all",
        action="store_true",
        help="Varre também outros arquivos além de EXE/DLL/AX/OCX/ASI/BIN",
    )
    args = ap.parse_args()

    game_dir = args.game_dir.resolve()
    gpk = args.gpk.resolve()

    if not game_dir.is_dir():
        print(f"ERRO: pasta do jogo não encontrada: {game_dir}")
        return 1

    if not gpk.is_file():
        print(f"ERRO: GPK não encontrado: {gpk}")
        return 1

    enc = read_encrypted_pidx(gpk)

    print("======================================")
    print("SHINY DAYS - XOR KEY FINDER")
    print("======================================")
    print(f"Jogo: {game_dir}")
    print(f"GPK:  {gpk}")
    print(f"PIDX criptografado: {len(enc):,} bytes")
    print(f"Início criptografado: {enc[:16].hex(' ').upper()}")
    print()

    files = list(iter_candidate_files(game_dir, args.all))
    print(f"Arquivos candidatos: {len(files)}")
    print()

    total = len(files)

    for i, p in enumerate(files, 1):
        rel = p.relative_to(game_dir)

        print(f"[{i}/{total}] {rel}")

        hits = scan_file(p, enc)

        for off, rot, key, result in hits:
            print()
            print("======================================")
            print("*** CHAVE ENCONTRADA ***")
            print("======================================")
            print(f"Arquivo:         {p}")
            print(f"Offset:          0x{off:X}")
            print(f"Rotação:         {rot}")
            print(f"Chave XOR:       {format_key(key)}")
            print(f"PIDX plain size: {result['index_len']:,}")
            print(
                "Zlib header:     "
                + result["zlib_header"].hex(" ").upper()
            )
            print(
                "Início do índice:"
                + " "
                + result["first_index_bytes"].hex(" ").upper()
            )
            print()
            print("Use esta chave no repacker.")
            return 0

    print()
    print("Nenhuma chave literal de 16 bytes foi encontrada nos módulos varridos.")
    print()
    print("Próximos passos:")
    print("  1. Rode novamente com --all.")
    print("  2. Se ainda não achar, a chave provavelmente é montada/transformada")
    print("     em runtime. Nesse caso use x64dbg e quebre em zlib/uncompress,")
    print("     ou trace a rotina que referencia STKFile0PIDX.")
    print()
    print("O script não alterou nenhum arquivo.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())