#!/usr/bin/env python3
"""Fluxo XML final do Summer Days Stage 8C.

Converte todos os textos traduziveis do projeto Stage 8 para XML e de volta.
Os quatro CENAS_XX.xml usam o conversor validado existente. As 1.546 unidades
compartilhadas sao expostas em TEXTOS_COMPARTILHADOS.xml.

Os JSONs continuam sendo a fonte de verdade para metadados. Na importacao,
somente o campo ``translation`` e copiado dos XMLs.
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

import summer_days_cenas_xml as cenas

FORMAT = "Summer Days Stage 8C final XML translation bundle"
XML_SCHEMA_VERSION = "1"
SHARED_XML = "TEXTOS_COMPARTILHADOS.xml"
SHARED_JSON = "TEXTOS_COMPARTILHADOS.json"


class FinalXmlError(RuntimeError):
    pass


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise FinalXmlError(f"JSON invalido: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise FinalXmlError(f"JSON raiz nao e objeto: {path}")
    return value


def load_shared(project: Path) -> dict[str, Any]:
    path = project / SHARED_JSON
    if not path.is_file():
        raise FinalXmlError(f"arquivo compartilhado ausente: {path}")
    doc = read_json(path)
    units = doc.get("translation_units")
    if not isinstance(units, list):
        raise FinalXmlError(f"translation_units ausente/invalido em {path}")
    seen_ids: set[str] = set()
    seen_pool: set[int] = set()
    for unit in units:
        if not isinstance(unit, dict):
            raise FinalXmlError(f"unidade compartilhada invalida em {path}")
        uid = unit.get("id")
        pool = unit.get("pool_index")
        original = unit.get("original")
        old_len = unit.get("original_byte_length")
        if not isinstance(uid, str) or not uid:
            raise FinalXmlError("id invalido em TEXTOS_COMPARTILHADOS.json")
        if not isinstance(pool, int):
            raise FinalXmlError(f"pool_index invalido: {uid}")
        if not isinstance(original, str):
            raise FinalXmlError(f"original invalido: {uid}")
        actual = len(original.encode("cp932", errors="strict"))
        if old_len != actual:
            raise FinalXmlError(
                f"original_byte_length incorreto em {uid}: {old_len} != {actual}"
            )
        if uid in seen_ids or pool in seen_pool:
            raise FinalXmlError(f"id/pool_index duplicado em compartilhados: {uid}/{pool}")
        seen_ids.add(uid)
        seen_pool.add(pool)
    return doc


def text_element(parent: ET.Element, tag: str, value: str | None) -> ET.Element:
    return cenas.text_element(parent, tag, value)


def optional_attr(value: Any) -> str:
    return cenas.optional_attr(value)


def export_shared(project: Path, xml_dir: Path) -> dict[str, Any]:
    doc = load_shared(project)
    units = doc["translation_units"]
    source_sha = ((doc.get("source") or {}).get("sha256")) or ""
    root = ET.Element(
        "summer_days_shared_translations",
        {
            "format": FORMAT,
            "xml_schema_version": XML_SCHEMA_VERSION,
            "stage8_schema_version": str(doc.get("schema_version", "8")),
            "entry_count": str(len(units)),
            "source_sha256": source_sha,
        },
    )
    note = ET.SubElement(root, "instructions")
    note.text = (
        "Edite somente o texto dentro de <translation>. Nao altere IDs, original, "
        "atributos, ocorrencias, vozes ou metadados. max_bytes e somente informativo."
    )
    for unit in units:
        entry = ET.SubElement(
            root,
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
    payload = ET.tostring(
        root, encoding="utf-8", xml_declaration=True, short_empty_elements=True
    ).replace(b"\r", b"&#13;")
    out = xml_dir / SHARED_XML
    out.write_bytes(payload)
    return {"xml": out.name, "entries": len(units), "bytes": out.stat().st_size}


def parse_xml_secure(path: Path) -> ET.Element:
    return cenas.parse_xml_secure(path)


def validate_shared(project: Path, xml_dir: Path) -> tuple[dict[str, str | None], dict[str, Any]]:
    doc = load_shared(project)
    units = doc["translation_units"]
    expected = {unit["id"]: unit for unit in units}
    path = xml_dir / SHARED_XML
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    translations: dict[str, str | None] = {}
    translated = 0
    larger = 0

    if not path.is_file():
        return {}, {
            "all_checks_pass": False,
            "total_entries": len(units),
            "translated_entries": 0,
            "untranslated_entries": len(units),
            "translations_larger_than_original": 0,
            "errors": [{"file": str(path), "error": "arquivo XML ausente"}],
            "warnings": [],
        }

    try:
        root = parse_xml_secure(path)
    except Exception as exc:
        return {}, {
            "all_checks_pass": False,
            "total_entries": len(units),
            "translated_entries": 0,
            "untranslated_entries": len(units),
            "translations_larger_than_original": 0,
            "errors": [{"file": str(path), "error": str(exc)}],
            "warnings": [],
        }

    if root.tag != "summer_days_shared_translations":
        errors.append({"file": str(path), "error": "elemento raiz inesperado", "value": root.tag})
    if root.get("format") != FORMAT or root.get("xml_schema_version") != XML_SCHEMA_VERSION:
        errors.append({"file": str(path), "error": "formato/versao XML incompatível"})
    if root.get("entry_count") != str(len(units)):
        errors.append({"file": str(path), "error": "entry_count alterado"})
    source_sha = ((doc.get("source") or {}).get("sha256")) or ""
    if root.get("source_sha256", "") != source_sha:
        errors.append({"file": str(path), "error": "source_sha256 alterado"})

    seen: set[str] = set()
    for entry in root.findall("entry"):
        uid = entry.get("id")
        if not uid or uid not in expected:
            errors.append({"file": str(path), "error": "entry desconhecida", "id": uid})
            continue
        if uid in seen:
            errors.append({"file": str(path), "error": "entry duplicada", "id": uid})
            continue
        seen.add(uid)
        unit = expected[uid]
        if entry.get("pool_index") != str(unit["pool_index"]):
            errors.append({"file": str(path), "id": uid, "error": "pool_index alterado"})
        if entry.get("max_bytes") != str(unit["original_byte_length"]):
            errors.append({"file": str(path), "id": uid, "error": "max_bytes alterado"})
        if entry.get("global_occurrence_count") != str(unit.get("global_occurrence_count", "")):
            errors.append({"file": str(path), "id": uid, "error": "global_occurrence_count alterado"})
        originals = entry.findall("original")
        tr_elements = entry.findall("translation")
        if len(originals) != 1 or (originals[0].text or "") != unit["original"]:
            errors.append({"file": str(path), "id": uid, "error": "original alterado"})
        if len(tr_elements) != 1:
            errors.append({"file": str(path), "id": uid, "error": "translation ausente ou duplicada"})
            continue
        tr_el = tr_elements[0]
        if list(tr_el):
            errors.append({"file": str(path), "id": uid, "error": "translation contem elementos XML internos"})
            continue
        translation = tr_el.text
        if translation == "":
            translation = None
        if translation is not None:
            if "\x00" in translation:
                errors.append({"file": str(path), "id": uid, "error": "translation contem NUL"})
                continue
            try:
                actual = len(cenas.encode_ptbr(translation))
            except UnicodeEncodeError as exc:
                errors.append({
                    "file": str(path), "id": uid,
                    "error": "caractere nao suportado pelo CP932/EUDC",
                    "character": exc.object[exc.start:exc.end],
                })
                continue
            if actual > unit["original_byte_length"]:
                larger += 1
            if translation.count("\n") + 1 > 2:
                warnings.append({"file": str(path), "id": uid, "warning": "traducao tem mais de duas linhas"})
            translated += 1
        translations[uid] = translation

    missing = sorted(set(expected) - seen)
    if missing:
        errors.append({
            "file": str(path), "error": "entries ausentes", "count": len(missing),
            "first_ids": missing[:20],
        })
    if larger:
        warnings.append({
            "warning": f"{larger} traducoes compartilhadas excedem o tamanho original; permitido pela Stage 8C"
        })
    return translations, {
        "all_checks_pass": not errors,
        "total_entries": len(units),
        "translated_entries": translated,
        "untranslated_entries": len(units) - translated,
        "translations_larger_than_original": larger,
        "errors": errors,
        "warnings": warnings,
    }


def expected_xml_files() -> list[str]:
    return [*(f"CENAS_{folder}.xml" for folder in cenas.EXPECTED_FOLDERS), SHARED_XML]


def export_all(project: Path, xml_dir: Path, force: bool) -> dict[str, Any]:
    if not (project / "CENAS").is_dir():
        raise FinalXmlError(f"CENAS nao encontrada em {project}")
    load_shared(project)
    xml_dir.mkdir(parents=True, exist_ok=True)
    existing = [xml_dir / name for name in expected_xml_files() if (xml_dir / name).exists()]
    if existing and not force:
        raise FinalXmlError(
            "XMLs ja existem e nao serao sobrescritos: " + ", ".join(p.name for p in existing)
            + ". Use --force somente se deseja regerar e perder edicoes desses XMLs."
        )
    scene_report = cenas.export_xml(project / "CENAS", xml_dir)
    shared_report = export_shared(project, xml_dir)
    return {
        "format": FORMAT,
        "xml_schema_version": int(XML_SCHEMA_VERSION),
        "operation": "export",
        "all_checks_pass": True,
        "scene_xmls": scene_report,
        "shared_xml": shared_report,
        "scene_entries": scene_report["total_entries"],
        "shared_entries": shared_report["entries"],
        "total_entries": scene_report["total_entries"] + shared_report["entries"],
        "xml_files": expected_xml_files(),
    }


def validate_all(project: Path, xml_dir: Path, require_complete: bool) -> tuple[dict[str, Any], dict[str, str | None]]:
    scene_trans, scene_report = cenas.validate_xml(project / "CENAS", xml_dir)
    shared_trans, shared_report = validate_shared(project, xml_dir)
    errors = [*scene_report.get("errors", []), *shared_report.get("errors", [])]
    warnings = [*scene_report.get("warnings", []), *shared_report.get("warnings", [])]
    total = scene_report.get("total_entries", 0) + shared_report.get("total_entries", 0)
    translated = scene_report.get("translated_entries", 0) + shared_report.get("translated_entries", 0)
    untranslated = total - translated
    if require_complete and untranslated:
        errors.append({
            "error": "traducao incompleta",
            "untranslated_entries": untranslated,
            "detail": "Todos os cinco XMLs devem ter <translation> preenchido no fluxo final."
        })
    report = {
        "format": FORMAT,
        "xml_schema_version": int(XML_SCHEMA_VERSION),
        "operation": "validate",
        "require_complete": require_complete,
        "all_checks_pass": not errors,
        "scene_entries": scene_report.get("total_entries", 0),
        "shared_entries": shared_report.get("total_entries", 0),
        "total_entries": total,
        "translated_entries": translated,
        "untranslated_entries": untranslated,
        "translations_larger_than_original": (
            scene_report.get("translations_larger_than_original", 0)
            + shared_report.get("translations_larger_than_original", 0)
        ),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "scene_report": scene_report,
        "shared_report": shared_report,
    }
    flat_scene: dict[str, str | None] = {}
    for folder_map in scene_trans.values():
        flat_scene.update(folder_map)
    return report, {**flat_scene, **shared_trans}


def next_backup(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = path.with_name(f"{path.name}_backup_{stamp}")
    serial = 2
    while candidate.exists():
        candidate = path.with_name(f"{path.name}_backup_{stamp}_{serial}")
        serial += 1
    return candidate


def import_all(project: Path, xml_dir: Path, require_complete: bool) -> dict[str, Any]:
    report, translations = validate_all(project, xml_dir, require_complete)
    if not report["all_checks_pass"]:
        raise FinalXmlError(
            f"XML reprovado: {report['error_count']} erro(s). Consulte o relatorio antes de importar."
        )

    shared_path = project / SHARED_JSON
    shared_doc = load_shared(project)
    temp_shared = shared_path.with_name(f".{shared_path.name}.new")
    copied = json.loads(json.dumps(shared_doc, ensure_ascii=False))
    for unit in copied["translation_units"]:
        unit["translation"] = translations[unit["id"]]
    temp_shared.write_text(json.dumps(copied, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    scene_result: dict[str, Any] | None = None
    shared_backup: Path | None = None
    try:
        scene_result = cenas.import_xml(project / "CENAS", xml_dir, project / "CENAS")
        shared_backup = next_backup(shared_path)
        shared_path.rename(shared_backup)
        temp_shared.rename(shared_path)
    except Exception:
        if temp_shared.exists():
            temp_shared.unlink(missing_ok=True)
        if shared_backup and shared_backup.exists() and not shared_path.exists():
            shared_backup.rename(shared_path)
        if scene_result and scene_result.get("previous_output_backup"):
            backup = Path(scene_result["previous_output_backup"])
            current = project / "CENAS"
            if backup.exists():
                if current.exists():
                    shutil.rmtree(current, ignore_errors=True)
                backup.rename(current)
        raise

    result = dict(report)
    result["operation"] = "import"
    result["scene_json_files_written"] = scene_result.get("json_files_written", 0) if scene_result else 0
    result["scene_backup"] = scene_result.get("previous_output_backup") if scene_result else None
    result["shared_backup"] = str(shared_backup) if shared_backup else None
    return result


def write_report(report: dict[str, Any], path: Path | None) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def print_summary(report: dict[str, Any]) -> None:
    if report.get("operation") == "export":
        print(
            f"OK: {report['total_entries']} unidades exportadas para 5 XMLs "
            f"({report['scene_entries']} locais + {report['shared_entries']} compartilhadas)."
        )
        for name in report["xml_files"]:
            print(f"  - {name}")
        return
    status = "APROVADO" if report.get("all_checks_pass") else "REPROVADO"
    print(
        f"{status}: {report.get('translated_entries', 0)}/{report.get('total_entries', 0)} traduzidas; "
        f"{report.get('untranslated_entries', 0)} vazias; "
        f"{report.get('error_count', 0)} erro(s); {report.get('warning_count', 0)} aviso(s)."
    )
    if report.get("operation") == "import" and report.get("all_checks_pass"):
        print("XMLs importados para os JSONs do projeto.")
        if report.get("scene_backup"):
            print(f"Backup CENAS: {report['scene_backup']}")
        if report.get("shared_backup"):
            print(f"Backup compartilhados: {report['shared_backup']}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("export", "validate", "import"):
        sp = sub.add_parser(command)
        sp.add_argument("--project", required=True, type=Path)
        sp.add_argument("--xml-dir", required=True, type=Path)
        sp.add_argument("--report", type=Path)
        if command == "export":
            sp.add_argument("--force", action="store_true")
        if command in ("validate", "import"):
            sp.add_argument("--require-complete", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "export":
            report = export_all(args.project.resolve(), args.xml_dir.resolve(), args.force)
        elif args.command == "validate":
            report, _ = validate_all(args.project.resolve(), args.xml_dir.resolve(), args.require_complete)
        else:
            report = import_all(args.project.resolve(), args.xml_dir.resolve(), args.require_complete)
        write_report(report, args.report)
        print_summary(report)
        return 0 if report.get("all_checks_pass", True) else 1
    except (FinalXmlError, cenas.ConversionError, OSError, UnicodeError, ValueError, KeyError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
