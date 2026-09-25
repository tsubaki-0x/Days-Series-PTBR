#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pipeline_common import resolve_script_j, OUTPUT_ROOT, sha256_file


def main() -> int:
    try:
        src_root = resolve_script_j()
        out_root = OUTPUT_ROOT / "romfs" / "Script" / "script_j"
        if not out_root.is_dir():
            print("[FAIL] OUTPUT\\romfs\\Script\\script_j não existe. Rode 90_GERAR_ROMFS_PARCIAL.bat primeiro.")
            return 1

        src_files = sorted(p for p in src_root.rglob("*.txt") if p.name.lower() != "namelist.txt")
        missing = []
        mismatched = []
        identical = 0
        for src in src_files:
            rel = src.relative_to(src_root)
            dst = out_root / rel
            if not dst.is_file():
                missing.append(rel.as_posix())
                continue
            if src.read_bytes() == dst.read_bytes():
                identical += 1
            else:
                mismatched.append((rel.as_posix(), sha256_file(src), sha256_file(dst)))

        extra = []
        expected = {p.relative_to(src_root).as_posix() for p in src_files}
        for dst in out_root.rglob("*.txt"):
            rel = dst.relative_to(out_root).as_posix()
            if rel not in expected:
                extra.append(rel)

        print(f"[INFO] scripts comparados: {len(src_files)}")
        print(f"[INFO] byte-idênticos: {identical}")
        if missing:
            print(f"[FAIL] ausentes na saída: {len(missing)}")
            for p in missing[:20]:
                print("       ", p)
        if mismatched:
            print(f"[FAIL] divergentes: {len(mismatched)}")
            for rel, a, b in mismatched[:20]:
                print(f"       {rel}\n         original={a}\n         output  ={b}")
        if extra:
            print(f"[FAIL] TXT extras na saída: {len(extra)}")
            for p in extra[:20]:
                print("       ", p)

        if missing or mismatched or extra:
            print("[FAIL] Round-trip não é byte-idêntico.")
            return 1

        print(f"[PASS] Round-trip: {identical}/{len(src_files)} scripts byte-idênticos ao original.")
        print("[INFO] common.arc não é comparado aqui porque a build parcial aplica o remapeamento de fonte deliberadamente.")
        return 0
    except (OSError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
