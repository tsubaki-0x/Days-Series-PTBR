# SYSTEM

Área local para recursos auxiliares de `System.GPK`.

Para o patch de fonte atual, coloque:

```text
SYSTEM\FONTDATA_ENG.DAT
```

e execute:

```bat
python TOOLS\system_font_patch_v4_school_shiny.py
```

O patcher suporta School Days HQ e Shiny Days, aceita alteração de tamanho do FONTDATA e reconstrói o PIDX/offsets quando necessário.

Assets proprietários e GPKs não devem ser versionados.
