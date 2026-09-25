#!/usr/bin/env python3
"""End-to-end self-test for the packaged Summer Days Stage 8C toolkit."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

from summer_days_ptbr_codec import PTBR_PROFILE
from summer_days_stage8 import build_model, file_hash, repack
from summer_days_variable_repack import build_variable_repack


def write_canonical(path: Path, source_hash: str, units: list[dict]) -> None:
    path.write_text(
        json.dumps(
            {
                "format": "Summer Days Stage 8C self-test translations",
                "schema_version": "8C",
                "source": {"sha256": source_hash},
                "encoding_profile": PTBR_PROFILE,
                "translation_units": units,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def set_project_translation(project: Path, pool_index: int, translation: str) -> None:
    paths = [
        *sorted((project / "CENAS").rglob("*.json")),
        project / "TEXTOS_COMPARTILHADOS.json",
    ]
    for path in paths:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
        for unit in doc.get("translation_units", []):
            if unit.get("pool_index") == pool_index:
                unit["translation"] = translation
                path.write_text(
                    json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                return
    raise RuntimeError(f"pool_index {pool_index} nao encontrado no projeto")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    model = build_model(args.input)
    expected = {
        "source_hash": "91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51",
        "occurrences": 21614,
        "units": 16078,
        "voices": 23969,
        "linked": 20474,
        "ambiguous": 0,
        "route_groups": 60,
        "image_groups": 25,
    }
    actual = {
        "source_hash": model["source_hash"],
        "occurrences": len(model["occurrences"]),
        "units": len(model["units"]),
        "voices": len(model["voices"]),
        "linked": model["link_summary"]["linked"],
        "ambiguous": model["link_summary"]["ambiguous"],
        "route_groups": model["selections"]["route_dispatch"]["group_count"],
        "image_groups": model["selections"]["image_ui"]["group_count"],
    }
    if actual != expected:
        raise SystemExit(f"FAIL: contagens inesperadas\nexpected={expected}\nactual={actual}")

    entries = model["entries"]
    with tempfile.TemporaryDirectory(prefix="summerdays_stage8c_") as temp:
        root = Path(temp)

        # 1. Projeto vazio: o repack deve permanecer byte-identico.
        noop_output = root / "noop.rio"
        noop_report = repack(
            args.input,
            args.project,
            noop_output,
            root / "noop_report.json",
            root / "noop_canonical.json",
        )
        if not noop_report["all_checks_pass"] or file_hash(noop_output) != file_hash(args.input):
            raise SystemExit("FAIL: round-trip vazio nao foi byte-identico")

        # 2. Encurtamento no inicio: cria filler invisivel antes de 0x8000.
        short_index = 538
        short_canonical = root / "short.json"
        write_canonical(
            short_canonical,
            model["source_hash"],
            [{
                "pool_index": short_index,
                "original": entries[short_index].text,
                "translation": "Oi",
            }],
        )
        short_report = build_variable_repack(
            args.input,
            short_canonical,
            root / "short.rio",
            root / "short_report.json",
        )
        if not short_report["all_checks_pass"] or short_report["summary"]["boundary_filler_bytes"] <= 0:
            raise SystemExit("FAIL: teste do filler da fronteira 0x8000")

        # 3. Crescimento acima do slot individual pelo fluxo completo.
        project_copy = root / "project"
        shutil.copytree(args.project, project_copy)
        long_index = 1396
        long_translation = "TESTE_VARIAVEL_STAGE_8C_" * 8
        if len(long_translation.encode("cp932")) <= len(entries[long_index].raw):
            raise SystemExit("FAIL: texto de teste nao excedeu o slot original")
        set_project_translation(project_copy, long_index, long_translation)
        long_report = repack(
            args.input,
            project_copy,
            root / "long.rio",
            root / "long_report.json",
            root / "long_canonical.json",
        )
        if not long_report["all_checks_pass"]:
            raise SystemExit("FAIL: repack com texto maior foi reprovado")
        if long_report["summary"]["pool_delta"] <= 0:
            raise SystemExit("FAIL: o pool nao cresceu no teste de texto longo")

    print("PASS: extracao, no-op, filler 0x8000 e traducao maior que o original")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
