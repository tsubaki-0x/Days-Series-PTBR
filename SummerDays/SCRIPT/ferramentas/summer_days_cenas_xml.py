#!/usr/bin/env python3
"""Converte os JSONs de cenas da Stage 8 para quatro XMLs e de volta.

O XML e uma interface de traducao. Os JSONs-base continuam sendo a fonte de
verdade para todos os metadados; na importacao, somente o campo ``translation``
e copiado do XML.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any


FORMAT = "Summer Days Stage 8 XML translation bundle"
XML_SCHEMA_VERSION = "1"
EXPECTED_FOLDERS = ("01", "02", "03", "04")
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

PTBR_CHARACTERS = (
    "á", "à", "â", "ã", "é", "ê", "í", "ó", "ô", "õ", "ú", "ü", "ç",
    "Á", "À", "Â", "Ã", "É", "Ê", "Í", "Ó", "Ô", "Õ", "Ú", "Ü", "Ç",
    "ª", "º",
)


class ConversionError(RuntimeError):
    pass


def _trail_byte(ordinal: int) -> int:
    value = 0x40 + ordinal
    if value >= 0x7F:
        value += 1
    return value


PTBR_TO_BYTES = {
    char: bytes((0xF0, _trail_byte(index)))
    for index, char in enumerate(PTBR_CHARACTERS)
}


def encode_ptbr(text: str) -> bytes:
    chunks: list[bytes] = []
    for char in text:
        mapped = PTBR_TO_BYTES.get(char)
        if mapped is not None:
            chunks.append(mapped)
        else:
            chunks.append(char.encode("cp932", errors="strict"))
    return b"".join(chunks)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConversionError(f"JSON invalido: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ConversionError(f"JSON raiz nao e objeto: {path}")
    return value


def load_json_project(root: Path) -> dict[str, list[tuple[Path, dict[str, Any]]]]:
    if not root.is_dir():
        raise ConversionError(f"pasta JSON nao encontrada: {root}")
    result: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    global_ids: set[str] = set()
    global_pool_indices: set[int] = set()
    for folder in EXPECTED_FOLDERS:
        folder_path = root / folder
        files = sorted(folder_path.glob("*.json")) if folder_path.is_dir() else []
        if not files:
            raise ConversionError(f"nenhum JSON encontrado em {folder_path}")
        scenes: list[tuple[Path, dict[str, Any]]] = []
        scene_ids: set[str] = set()
        for path in files:
            doc = read_json(path)
            scene = doc.get("scene")
            units = doc.get("translation_units")
            if not isinstance(scene, str) or not scene:
                raise ConversionError(f"scene ausente/invalida em {path}")
            if scene in scene_ids:
                raise ConversionError(f"scene duplicada em {folder}: {scene}")
            if not isinstance(units, list):
                raise ConversionError(f"translation_units ausente/invalido em {path}")
            scene_ids.add(scene)
            for unit in units:
                if not isinstance(unit, dict):
                    raise ConversionError(f"unidade invalida em {path}")
                unit_id = unit.get("id")
                pool_index = unit.get("pool_index")
                original = unit.get("original")
                max_bytes = unit.get("original_byte_length")
                if not isinstance(unit_id, str) or not unit_id:
                    raise ConversionError(f"id de unidade invalido em {path}")
                if not isinstance(pool_index, int):
                    raise ConversionError(f"pool_index invalido em {path}: {unit_id}")
                if not isinstance(original, str):
                    raise ConversionError(f"original invalido em {path}: {unit_id}")
                actual_bytes = len(original.encode("cp932", errors="strict"))
                if max_bytes != actual_bytes:
                    raise ConversionError(
                        f"original_byte_length incorreto em {path}: {unit_id}: "
                        f"{max_bytes} != {actual_bytes}"
                    )
                if unit_id in global_ids:
                    raise ConversionError(f"id duplicado no projeto: {unit_id}")
                if pool_index in global_pool_indices:
                    raise ConversionError(f"pool_index duplicado no projeto: {pool_index}")
                global_ids.add(unit_id)
                global_pool_indices.add(pool_index)
            scenes.append((path, doc))
        result[folder] = scenes
    return result


def text_element(parent: ET.Element, tag: str, value: str | None) -> ET.Element:
    element = ET.SubElement(parent, tag, {XML_SPACE: "preserve"})
    if value not in (None, ""):
        element.text = value
    return element


def optional_attr(value: Any) -> str:
    return "" if value is None else str(value)


def export_xml(json_root: Path, xml_root: Path) -> dict[str, Any]:
    project = load_json_project(json_root)
    xml_root.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "format": FORMAT,
        "xml_schema_version": int(XML_SCHEMA_VERSION),
        "operation": "export",
        "folders": {},
    }
    total_scenes = 0
    total_units = 0
    for folder, scenes in project.items():
        unit_count = sum(len(doc["translation_units"]) for _, doc in scenes)
        root = ET.Element(
            "summer_days_translations",
            {
                "format": FORMAT,
                "xml_schema_version": XML_SCHEMA_VERSION,
                "stage8_schema_version": "8",
                "folder": folder,
                "scene_count": str(len(scenes)),
                "entry_count": str(unit_count),
            },
        )
        note = ET.SubElement(root, "instructions")
        note.text = (
            "Edite somente o texto dentro de <translation>. Nao altere IDs, "
            "original, atributos, cenas ou ocorrencias. Traducoes vazias "
            "permanecem em japones."
        )
        for source_path, doc in scenes:
            scene_element = ET.SubElement(
                root,
                "scene",
                {"id": doc["scene"], "source_file": source_path.name},
            )
            for unit in doc["translation_units"]:
                entry = ET.SubElement(
                    scene_element,
                    "entry",
                    {
                        "id": unit["id"],
                        "pool_index": str(unit["pool_index"]),
                        "max_bytes": str(unit["original_byte_length"]),
                        "global_occurrence_count": str(unit.get("global_occurrence_count", "")),
                    },
                )
                text_element(entry, "original", unit["original"])
                text_element(entry, "translation", unit.get("translation"))
                occurrences_element = ET.SubElement(entry, "occurrences")
                for occurrence in unit.get("occurrences", []):
                    offset = occurrence.get("assignment_sequence_offset") or {}
                    occurrence_element = ET.SubElement(
                        occurrences_element,
                        "occurrence",
                        {
                            "id": optional_attr(occurrence.get("id")),
                            "scene": optional_attr(occurrence.get("scene")),
                            "assignment_slot": optional_attr(occurrence.get("assignment_slot")),
                            "offset_decimal": optional_attr(offset.get("decimal")),
                            "offset_hex": optional_attr(offset.get("hex")),
                        },
                    )
                    for voice in occurrence.get("voice_links", []):
                        speaker = voice.get("speaker") or {}
                        timing = voice.get("timing") or {}
                        ET.SubElement(
                            occurrence_element,
                            "voice",
                            {
                                "event_id": optional_attr(voice.get("voice_event_id")),
                                "path": optional_attr(voice.get("voice_path")),
                                "render_channel": optional_attr(voice.get("render_channel")),
                                "speaker_ptbr": optional_attr(speaker.get("name_ptbr")),
                                "speaker_jp": optional_attr(speaker.get("name_jp")),
                                "speaker_confidence": optional_attr(speaker.get("confidence")),
                                "channel_parameter": optional_attr(timing.get("channel_parameter")),
                                "start": optional_attr(timing.get("start")),
                                "end": optional_attr(timing.get("end")),
                                "sync": optional_attr(timing.get("sync")),
                                "link_status": optional_attr(voice.get("link_status")),
                            },
                        )
        ET.indent(root, space="  ")
        output = xml_root / f"CENAS_{folder}.xml"
        # XML 1.0 normaliza CR e CRLF literais para LF durante o parse. Um dos
        # textos originais usa CRLF, entao escrevemos CR como referencia
        # numerica para garantir round-trip byte a byte do campo original.
        payload = ET.tostring(
            root, encoding="utf-8", xml_declaration=True, short_empty_elements=True
        ).replace(b"\r", b"&#13;")
        output.write_bytes(payload)
        report["folders"][folder] = {
            "xml": output.name,
            "scenes": len(scenes),
            "entries": unit_count,
            "bytes": output.stat().st_size,
        }
        total_scenes += len(scenes)
        total_units += unit_count
    report["total_scenes"] = total_scenes
    report["total_entries"] = total_units
    return report


def parse_xml_secure(path: Path) -> ET.Element:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ConversionError(f"nao foi possivel ler {path}: {exc}") from exc
    upper = raw.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ConversionError(f"DOCTYPE/ENTITY nao e permitido em {path}")
    try:
        return ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ConversionError(f"XML invalido em {path}: {exc}") from exc


def validate_xml(
    json_root: Path, xml_root: Path
) -> tuple[dict[str, dict[str, str | None]], dict[str, Any]]:
    project = load_json_project(json_root)
    translations: dict[str, dict[str, str | None]] = {}
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    over_original_count = 0
    over_original_samples: list[dict[str, Any]] = []
    translated = 0
    total = 0

    for folder, scenes in project.items():
        expected_scenes = {doc["scene"]: (path, doc) for path, doc in scenes}
        path = xml_root / f"CENAS_{folder}.xml"
        if not path.is_file():
            errors.append({"file": str(path), "error": "arquivo XML ausente"})
            continue
        try:
            root = parse_xml_secure(path)
        except ConversionError as exc:
            errors.append({"file": str(path), "error": str(exc)})
            continue
        if root.tag != "summer_days_translations":
            errors.append({"file": str(path), "error": "elemento raiz inesperado", "value": root.tag})
            continue
        if root.get("format") != FORMAT or root.get("xml_schema_version") != XML_SCHEMA_VERSION:
            errors.append({"file": str(path), "error": "formato/versao XML incompatível"})
        if root.get("folder") != folder:
            errors.append({"file": str(path), "error": "pasta declarada incorreta", "value": root.get("folder")})

        folder_translations: dict[str, str | None] = {}
        seen_scenes: set[str] = set()
        for scene_element in root.findall("scene"):
            scene_id = scene_element.get("id")
            if not scene_id or scene_id not in expected_scenes:
                errors.append({"file": str(path), "error": "scene desconhecida", "scene": scene_id})
                continue
            if scene_id in seen_scenes:
                errors.append({"file": str(path), "error": "scene duplicada", "scene": scene_id})
                continue
            seen_scenes.add(scene_id)
            source_path, doc = expected_scenes[scene_id]
            if scene_element.get("source_file") != source_path.name:
                errors.append({"file": str(path), "scene": scene_id, "error": "source_file alterado"})
            expected_units = {unit["id"]: unit for unit in doc["translation_units"]}
            seen_units: set[str] = set()
            for entry in scene_element.findall("entry"):
                unit_id = entry.get("id")
                if not unit_id or unit_id not in expected_units:
                    errors.append({"file": str(path), "scene": scene_id, "error": "entry desconhecida", "id": unit_id})
                    continue
                if unit_id in seen_units:
                    errors.append({"file": str(path), "scene": scene_id, "error": "entry duplicada", "id": unit_id})
                    continue
                seen_units.add(unit_id)
                unit = expected_units[unit_id]
                if entry.get("pool_index") != str(unit["pool_index"]):
                    errors.append({"file": str(path), "scene": scene_id, "id": unit_id, "error": "pool_index alterado"})
                if entry.get("max_bytes") != str(unit["original_byte_length"]):
                    errors.append({"file": str(path), "scene": scene_id, "id": unit_id, "error": "max_bytes alterado"})
                original_elements = entry.findall("original")
                translation_elements = entry.findall("translation")
                if len(original_elements) != 1 or (original_elements[0].text or "") != unit["original"]:
                    errors.append({"file": str(path), "scene": scene_id, "id": unit_id, "error": "original alterado"})
                if len(translation_elements) != 1:
                    errors.append({"file": str(path), "scene": scene_id, "id": unit_id, "error": "translation ausente ou duplicada"})
                    continue
                translation_element = translation_elements[0]
                if list(translation_element):
                    errors.append({"file": str(path), "scene": scene_id, "id": unit_id, "error": "translation contem elementos XML internos"})
                    continue
                translation = translation_element.text
                if translation == "":
                    translation = None
                if translation is not None:
                    if "\x00" in translation:
                        errors.append({"file": str(path), "scene": scene_id, "id": unit_id, "error": "translation contem NUL"})
                        continue
                    try:
                        actual_bytes = len(encode_ptbr(translation))
                    except UnicodeEncodeError as exc:
                        errors.append({
                            "file": str(path), "scene": scene_id, "id": unit_id,
                            "error": "caractere nao suportado pelo CP932/EUDC",
                            "character": exc.object[exc.start:exc.end],
                        })
                        continue
                    max_bytes = unit["original_byte_length"]
                    if actual_bytes > max_bytes:
                        over_original_count += 1
                        if len(over_original_samples) < 100:
                            over_original_samples.append({
                                "file": str(path), "scene": scene_id, "id": unit_id,
                                "translation_bytes": actual_bytes, "max_bytes": max_bytes,
                            })
                    if translation.count("\n") + 1 > 2:
                        warnings.append({
                            "file": str(path), "scene": scene_id, "id": unit_id,
                            "warning": "traducao tem mais de duas linhas",
                        })
                    translated += 1
                folder_translations[unit_id] = translation
            missing_units = sorted(set(expected_units) - seen_units)
            if missing_units:
                errors.append({
                    "file": str(path), "scene": scene_id,
                    "error": "entries ausentes", "count": len(missing_units),
                    "first_ids": missing_units[:20],
                })
            total += len(expected_units)
        missing_scenes = sorted(set(expected_scenes) - seen_scenes)
        if missing_scenes:
            errors.append({
                "file": str(path), "error": "scenes ausentes",
                "count": len(missing_scenes), "first_scenes": missing_scenes[:20],
            })
        translations[folder] = folder_translations

    if over_original_count:
        warnings.append({
            "warning": (
                f"{over_original_count} traducoes excedem o tamanho original; "
                "isso e permitido pela Stage 8C"
            ),
            "first_entries": over_original_samples,
        })
    report = {
        "format": FORMAT,
        "xml_schema_version": int(XML_SCHEMA_VERSION),
        "operation": "validate",
        "all_checks_pass": not errors,
        "total_entries": total,
        "translated_entries": translated,
        "untranslated_entries": total - translated,
        "translations_larger_than_original": over_original_count,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }
    return translations, report


def write_report(report: dict[str, Any], path: Path | None) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def next_backup_path(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = path.with_name(f"{path.name}_backup_{stamp}")
    serial = 2
    while candidate.exists():
        candidate = path.with_name(f"{path.name}_backup_{stamp}_{serial}")
        serial += 1
    return candidate


def import_xml(json_root: Path, xml_root: Path, output_root: Path) -> dict[str, Any]:
    translations, report = validate_xml(json_root, xml_root)
    if not report["all_checks_pass"]:
        raise ConversionError(
            f"XML reprovado: {report['error_count']} erro(s). "
            "Execute validate e consulte o relatorio."
        )
    project = load_json_project(json_root)
    output_root.parent.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix=f".{output_root.name}_", dir=output_root.parent))
    backup: Path | None = None
    try:
        for folder, scenes in project.items():
            out_folder = temp_root / folder
            out_folder.mkdir(parents=True, exist_ok=True)
            for source_path, doc in scenes:
                copied = json.loads(json.dumps(doc, ensure_ascii=False))
                for unit in copied["translation_units"]:
                    unit["translation"] = translations[folder][unit["id"]]
                target = out_folder / source_path.name
                target.write_text(
                    json.dumps(copied, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
        if output_root.exists():
            backup = next_backup_path(output_root)
            output_root.rename(backup)
        temp_root.rename(output_root)
    except Exception:
        if temp_root.exists():
            shutil.rmtree(temp_root, ignore_errors=True)
        if backup is not None and backup.exists() and not output_root.exists():
            backup.rename(output_root)
        raise
    result = dict(report)
    result["operation"] = "import"
    result["output_directory"] = str(output_root)
    result["previous_output_backup"] = str(backup) if backup else None
    result["json_files_written"] = sum(len(scenes) for scenes in project.values())
    return result


def print_summary(report: dict[str, Any]) -> None:
    operation = report.get("operation")
    if operation == "export":
        print(
            f"OK: {report['total_scenes']} cenas e {report['total_entries']} entradas "
            "exportadas para 4 XMLs."
        )
        return
    status = "APROVADO" if report.get("all_checks_pass") else "REPROVADO"
    print(
        f"{status}: {report.get('translated_entries', 0)} traduzidas; "
        f"{report.get('untranslated_entries', 0)} sem traducao; "
        f"{report.get('error_count', 0)} erro(s); "
        f"{report.get('warning_count', 0)} aviso(s)."
    )
    if operation == "import" and report.get("all_checks_pass"):
        print(f"JSONs gravados: {report['json_files_written']} em {report['output_directory']}")
        if report.get("previous_output_backup"):
            print(f"Saida anterior preservada em: {report['previous_output_backup']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("export", "validate", "import"):
        sub = subparsers.add_parser(command)
        sub.add_argument("--json-dir", required=True, type=Path)
        sub.add_argument("--xml-dir", required=True, type=Path)
        sub.add_argument("--report", type=Path)
        if command == "import":
            sub.add_argument("--out-dir", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "export":
            report = export_xml(args.json_dir, args.xml_dir)
        elif args.command == "validate":
            _, report = validate_xml(args.json_dir, args.xml_dir)
        else:
            report = import_xml(args.json_dir, args.xml_dir, args.out_dir)
        write_report(report, args.report)
        print_summary(report)
        return 0 if report.get("all_checks_pass", True) else 1
    except (ConversionError, OSError, UnicodeError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
