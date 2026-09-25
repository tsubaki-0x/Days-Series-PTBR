#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pipeline_common import PLAN_PATH
from ptbr_runtime_codec import load_remap, encode_ptbr_line


def main():
    plan=json.loads(PLAN_PATH.read_text(encoding='utf-8'))
    remap=load_remap(PLAN_PATH)
    samples=["Olá, mundo!", "Você está bem?", "Escolha uma opção.", "Não... eu não sei."]
    for s in samples:
        b,m=encode_ptbr_line(s,remap)
        if not b or m['runtime_temp_payload_bytes']>136:
            raise SystemExit('[FAIL] codec')
    print(f"[PASS] plano: {plan['format']} | remaps={len(plan['remap'])}")
    print(f"[PASS] codec: {len(samples)} amostras PT-BR")
    print('[PASS] autoteste core concluído.')
    return 0
if __name__=='__main__': raise SystemExit(main())
