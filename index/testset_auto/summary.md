# CS test set (automatic) screening summary

Screening, annotation and validation by qwen3.8:27b (no human review). Candidate order identical to the manual protocol (seed 2026, max 2 per course per class); candidates processed in that order until each quota was met. Quotas: flowchart 200, architecture 213, cycle 150, matrix 137, bar_chart 100, pie_chart 100, line_chart 100. matrix was planned at 150 but its pool (227 candidates) was exhausted with 137 kept, so the 13 slots went to architecture. Each figure's structured intermediate representation (TypeIR) follows the type-specific JSON schema in scripts/auto_testset.py (SCHEMAS).

| type | processed | misclassified | not_figure | blurry | too_simple | bad_crop | annotation_failed | kept | surplus | final | retried |
|---|---|---|---|---|---|---|---|---|---|---|---|
| flowchart | 373 | 58 | 9 | 37 | 23 | 45 | 1 | 200 | 0 | 200 | 2 |
| architecture | 318 | 21 | 4 | 29 | 10 | 37 | 4 | 213 | 0 | 213 | 4 |
| cycle | 254 | 10 | 0 | 36 | 12 | 41 | 5 | 150 | 0 | 150 | 2 |
| matrix | 227 | 30 | 5 | 17 | 11 | 23 | 4 | 137 | 0 | 137 | 1 |
| bar_chart | 253 | 2 | 1 | 106 | 17 | 21 | 6 | 100 | 0 | 100 | 2 |
| pie_chart | 383 | 2 | 1 | 206 | 16 | 51 | 7 | 100 | 0 | 100 | 2 |
| line_chart | 241 | 6 | 0 | 102 | 8 | 19 | 6 | 100 | 0 | 100 | 0 |
| **total** | 2049 | 129 | 20 | 533 | 97 | 237 | 33 | 1000 | 0 | 1000 | 13 |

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
