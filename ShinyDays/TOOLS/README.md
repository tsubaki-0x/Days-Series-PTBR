# TOOLS — Shiny Days

Conjunto mínimo de ferramentas usado pelo workspace de Shiny Days.

## Fluxo atual

- `ors2xml_fixed_v6_dynamic_folders.py` — ORS → XML com descoberta dinâmica de pastas;
- `xml2ors_fixed_v6_dynamic_multiline.py` — XML PT-BR → ORS com validação;
- `gpk_repack_v7_school_shiny.py` — reconstrução de `Script.GPK`;
- `system_font_patch_v4_school_shiny.py` — reconstrução de `System.GPK`/FONTDATA;
- `find_shiny_xor_key.py` — diagnóstico da chave PIDX/XOR de Shiny Days.

Os scripts calculam a raiz a partir desta pasta `TOOLS`. Assim, executar uma ferramenta daqui afeta somente o workspace `ShinyDays/` e não os arquivos de School Days HQ.
