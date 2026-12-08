# Business & Management test set (automatic) screening summary

Screening, annotation and validation by qwen3.8:27b (no human review). Candidate order identical to the manual protocol (seed 2026, max 2 per course per class); candidates processed in that order until each quota was met. Quotas: flowchart 200, architecture 200, cycle 150, matrix 150, bar_chart 100, pie_chart 100, line_chart 100. Each figure's structured intermediate representation (TypeIR) follows the type-specific JSON schema in scripts/auto_testset.py (SCHEMAS).

| type | processed | misclassified | not_figure | blurry | too_simple | bad_crop | annotation_failed | kept | surplus | final | retried |
|---|---|---|---|---|---|---|---|---|---|---|---|
| flowchart | 434 | 89 | 15 | 47 | 36 | 47 | 0 | 200 | 0 | 200 | 1 |
| architecture | 332 | 36 | 3 | 49 | 7 | 34 | 3 | 200 | 0 | 200 | 0 |
| cycle | 239 | 1 | 1 | 36 | 10 | 36 | 5 | 150 | 0 | 150 | 1 |
| matrix | 251 | 32 | 6 | 16 | 23 | 21 | 3 | 150 | 0 | 150 | 3 |
| bar_chart | 206 | 0 | 1 | 42 | 9 | 51 | 3 | 100 | 0 | 100 | 3 |
| pie_chart | 238 | 1 | 1 | 83 | 14 | 34 | 5 | 100 | 0 | 100 | 2 |
| line_chart | 250 | 4 | 3 | 112 | 7 | 18 | 6 | 100 | 0 | 100 | 0 |
| **total** | 1950 | 163 | 30 | 385 | 106 | 241 | 25 | 1000 | 0 | 1000 | 10 |

Removal reasons:
- `keep`: valid, legible figure of the labeled type, annotated and validated
- `misclassified`: a figure, but not of the labeled type (judge's true type recorded)
- `not_figure`: screenshot, photo, decorative art or plain text that passed the step-4 filter
- `blurry`: too low-resolution or blurry to read labels / values
- `too_simple`: too little structure (judge, or structural rule: see MIN_STRUCT)
- `bad_crop`: crop cuts off part of the figure or contains several unrelated figures
- `annotation_failed`: annotation violated the schema rules after one retry, or the model output was unparseable (runaway generation)

Structural too_simple rule:
- hierarchy: ≥3 nodes, ≥2 edges
- flowchart: ≥3 nodes, ≥2 edges
- architecture: ≥3 components
- cycle: ≥3 stages
- matrix: ≥2 rows and ≥2 columns, ≥3 non-empty cells
- bar_chart: ≥3 bars
- pie_chart: ≥2 slices
- line_chart: ≥3 points in total
