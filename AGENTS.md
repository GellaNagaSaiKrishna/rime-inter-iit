# Agent Guidelines

- Typst deck for the Team 3089 Rime Track 1 end-term presentation: 7 minutes, then 5 minutes of questions.
- Every number must match the final report (`vedant-repos/report/final-report`). Rival teams can raise technical contentions, so claim nothing the report does not.
- Never name the institute anywhere, including PDF metadata. Use "Team 3089" only.
- Be concise, plain and direct. No emojis, em dashes, semicolons or marketing language.
- Grayscale style from `lib.typ`: hierarchy from size, weight and spacing. One point per slide, with the finding in the band under the exhibit.
- Build: `TYPST_FONT_PATHS=/mnt/HDD/rime/fonts /mnt/HDD/rime/typst/typst compile main.typ`. Check overflow with `typst eval 'query(<overflow>)' --in main.typ`, which must return `[]`.
- Scratch builds go in `.tmp/`.
