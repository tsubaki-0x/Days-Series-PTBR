#!/usr/bin/env python3
"""PT-BR overlay codec for Summer Days' CP932 text pipeline.

Portuguese characters absent from CP932 are assigned to the Windows Japanese
user-defined character range.  CP932 bytes F040.. map to Unicode private-use
characters E000.. when the ANSI/GDI pipeline decodes them.  An EUDC font can
then supply the desired Portuguese glyphs without changing the VM string model.
"""

from __future__ import annotations

from typing import Final


STANDARD_PROFILE: Final = "cp932"
PTBR_PROFILE: Final = "cp932_ptbr_pua_v1"
SUPPORTED_PROFILES: Final = {STANDARD_PROFILE, PTBR_PROFILE}

PTBR_CHARACTERS: Final = (
    "á", "à", "â", "ã", "é", "ê", "í", "ó", "ô", "õ", "ú", "ü", "ç",
    "Á", "À", "Â", "Ã", "É", "Ê", "Í", "Ó", "Ô", "Õ", "Ú", "Ü", "Ç",
    "ª", "º",
)


def _trail_byte(ordinal: int) -> int:
    value = 0x40 + ordinal
    if value >= 0x7F:
        value += 1
    if value > 0xFC:
        raise ValueError("faixa CP932 privada esgotada")
    return value


PTBR_TO_BYTES: Final = {
    char: bytes((0xF0, _trail_byte(index)))
    for index, char in enumerate(PTBR_CHARACTERS)
}
PTBR_TO_PUA: Final = {
    char: chr(0xE000 + index) for index, char in enumerate(PTBR_CHARACTERS)
}
PUA_TO_PTBR: Final = {value: key for key, value in PTBR_TO_PUA.items()}


def encode_text(text: str, profile: str = STANDARD_PROFILE) -> bytes:
    if profile not in SUPPORTED_PROFILES:
        raise ValueError(f"perfil de codificacao desconhecido: {profile}")
    if profile == STANDARD_PROFILE:
        return text.encode("cp932", errors="strict")
    chunks: list[bytes] = []
    for char in text:
        mapped = PTBR_TO_BYTES.get(char)
        if mapped is not None:
            chunks.append(mapped)
        else:
            chunks.append(char.encode("cp932", errors="strict"))
    return b"".join(chunks)


def decode_runtime_text(raw: bytes, profile: str = STANDARD_PROFILE) -> str:
    decoded = raw.decode("cp932", errors="strict")
    if profile == STANDARD_PROFILE:
        return decoded
    if profile != PTBR_PROFILE:
        raise ValueError(f"perfil de codificacao desconhecido: {profile}")
    return "".join(PUA_TO_PTBR.get(char, char) for char in decoded)


def mapping_document() -> dict:
    return {
        "format": "Summer Days PT-BR CP932 private-use mapping",
        "schema_version": 1,
        "encoding_profile": PTBR_PROFILE,
        "mechanism": (
            "CP932 user-defined bytes decode to Unicode private-use characters; "
            "the Stage 6 EUDC font supplies the Portuguese glyphs"
        ),
        "mappings": [
            {
                "character": char,
                "cp932_bytes_hex": PTBR_TO_BYTES[char].hex(" ").upper(),
                "unicode_private_use": f"U+{ord(PTBR_TO_PUA[char]):04X}",
            }
            for char in PTBR_CHARACTERS
        ],
    }
