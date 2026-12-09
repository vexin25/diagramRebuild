# 轉換標記（v3：✗／有損 B／需推論 C）

由 `python -m eval.feasibility_report` 產生；規則見 `configs/rules/feasibility.yaml`、`configs/phi_map.yaml`。
IR 為 qwen3.8:27b 自動標註（未經人工確認）。

## cs（1000 張圖）

| 來源 → 目標 | n | ✗ | A | B | C | B+C | 有 Need_rel | 有 Need_attr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flowchart → timeline | 200 | 0% | 0% | 0% | 30% | 70% | 0% | 100% |
| flowchart → list | 200 | 0% | 29% | 63% | 0% | 8% | 0% | 8% |
| flowchart → cycle | 200 | 6% | 3% | 18% | 70% | 4% | 70% | 7% |
| flowchart → hierarchy | 200 | 0% | 0% | 0% | 34% | 66% | 100% | 34% |
| architecture → hierarchy | 213 | 0% | 5% | 23% | 8% | 64% | 27% | 67% |
| architecture → layered_stack | 213 | 0% | 0% | 0% | 6% | 94% | 100% | 15% |
| architecture → list | 213 | 0% | 1% | 85% | 0% | 15% | 0% | 15% |
| cycle → flowchart | 150 | 0% | 97% | 0% | 3% | 0% | 0% | 3% |
| cycle → list | 150 | 0% | 0% | 97% | 0% | 3% | 0% | 3% |
| cycle → timeline | 150 | 0% | 0% | 0% | 0% | 100% | 0% | 100% |
| cycle → hierarchy | 150 | 0% | 0% | 49% | 0% | 51% | 0% | 51% |
| matrix → list | 137 | 0% | 0% | 84% | 0% | 16% | 0% | 16% |
| matrix → bar_chart | 137 | 99% | 1% | 1% | 0% | 0% | 0% | 0% |
| bar_chart → pie_chart | 100 | 31% | 4% | 0% | 30% | 35% | 64% | 31% |
| bar_chart → line_chart | 100 | 0% | 21% | 0% | 79% | 0% | 67% | 38% |
| pie_chart → bar_chart | 100 | 0% | 37% | 0% | 63% | 0% | 0% | 63% |
| pie_chart → line_chart | 100 | 0% | 0% | 0% | 0% | 100% | 100% | 63% |
| line_chart → bar_chart | 100 | 0% | 96% | 0% | 4% | 0% | 0% | 4% |
| line_chart → pie_chart | 100 | 100% | 0% | 0% | 0% | 0% | 0% | 0% |

## business（1000 張圖）

| 來源 → 目標 | n | ✗ | A | B | C | B+C | 有 Need_rel | 有 Need_attr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flowchart → timeline | 200 | 0% | 0% | 0% | 43% | 57% | 0% | 100% |
| flowchart → list | 200 | 0% | 42% | 56% | 0% | 2% | 0% | 2% |
| flowchart → cycle | 200 | 5% | 1% | 16% | 78% | 0% | 78% | 2% |
| flowchart → hierarchy | 200 | 0% | 0% | 0% | 50% | 50% | 100% | 25% |
| architecture → hierarchy | 200 | 0% | 10% | 28% | 10% | 52% | 24% | 53% |
| architecture → layered_stack | 200 | 0% | 0% | 0% | 14% | 86% | 100% | 12% |
| architecture → list | 200 | 0% | 1% | 86% | 0% | 12% | 0% | 12% |
| cycle → flowchart | 150 | 0% | 96% | 0% | 4% | 0% | 0% | 4% |
| cycle → list | 150 | 0% | 0% | 96% | 0% | 4% | 0% | 4% |
| cycle → timeline | 150 | 0% | 0% | 0% | 0% | 100% | 0% | 100% |
| cycle → hierarchy | 150 | 0% | 0% | 47% | 0% | 53% | 0% | 53% |
| matrix → list | 150 | 0% | 0% | 89% | 0% | 11% | 0% | 11% |
| matrix → bar_chart | 150 | 100% | 0% | 0% | 0% | 0% | 0% | 0% |
| bar_chart → pie_chart | 100 | 55% | 9% | 0% | 19% | 17% | 34% | 12% |
| bar_chart → line_chart | 100 | 0% | 16% | 0% | 84% | 0% | 67% | 34% |
| pie_chart → bar_chart | 100 | 0% | 25% | 0% | 75% | 0% | 0% | 75% |
| pie_chart → line_chart | 100 | 0% | 0% | 0% | 0% | 100% | 100% | 75% |
| line_chart → bar_chart | 100 | 0% | 96% | 0% | 4% | 0% | 0% | 4% |
| line_chart → pie_chart | 100 | 100% | 0% | 0% | 0% | 0% | 0% | 0% |

## all（2000 張圖）

| 來源 → 目標 | n | ✗ | A | B | C | B+C | 有 Need_rel | 有 Need_attr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flowchart → timeline | 400 | 0% | 0% | 0% | 36% | 64% | 0% | 100% |
| flowchart → list | 400 | 0% | 36% | 59% | 0% | 4% | 0% | 5% |
| flowchart → cycle | 400 | 5% | 2% | 17% | 74% | 2% | 74% | 4% |
| flowchart → hierarchy | 400 | 0% | 0% | 0% | 42% | 58% | 100% | 29% |
| architecture → hierarchy | 413 | 0% | 7% | 25% | 9% | 58% | 26% | 60% |
| architecture → layered_stack | 413 | 0% | 0% | 0% | 10% | 90% | 100% | 14% |
| architecture → list | 413 | 0% | 1% | 85% | 0% | 14% | 0% | 14% |
| cycle → flowchart | 300 | 0% | 96% | 0% | 4% | 0% | 0% | 4% |
| cycle → list | 300 | 0% | 0% | 96% | 0% | 4% | 0% | 4% |
| cycle → timeline | 300 | 0% | 0% | 0% | 0% | 100% | 0% | 100% |
| cycle → hierarchy | 300 | 0% | 0% | 48% | 0% | 52% | 0% | 52% |
| matrix → list | 287 | 0% | 0% | 86% | 0% | 14% | 0% | 14% |
| matrix → bar_chart | 287 | 99% | 0% | 0% | 0% | 0% | 0% | 0% |
| bar_chart → pie_chart | 200 | 43% | 6% | 0% | 24% | 26% | 49% | 22% |
| bar_chart → line_chart | 200 | 0% | 18% | 0% | 82% | 0% | 67% | 36% |
| pie_chart → bar_chart | 200 | 0% | 31% | 0% | 69% | 0% | 0% | 69% |
| pie_chart → line_chart | 200 | 0% | 0% | 0% | 0% | 100% | 100% | 69% |
| line_chart → bar_chart | 200 | 0% | 96% | 0% | 4% | 0% | 0% | 4% |
| line_chart → pie_chart | 200 | 100% | 0% | 0% | 0% | 0% | 0% | 0% |

## 主要原因（all）

| 來源 → 目標 | 原因（次數） |
|---|---|
| flowchart → timeline | C need_attr time_for_all (400)<br>B not_on_single_path(branch/loop) (240)<br>B not_expressible (110)<br>C need_attr empty_labels (20) |
| flowchart → list | B not_on_single_path(branch/loop) (240)<br>B not_expressible (110)<br>C need_attr empty_labels (20) |
| flowchart → cycle | C need_rel order (295)<br>B node_off_main_loop (76)<br>B edge_off_main_loop (75)<br>✗ terminal_without_loop (42)<br>C need_attr empty_labels (17) |
| flowchart → hierarchy | C need_rel hierarchy (400)<br>B second_parent_or_loop (205)<br>B not_expressible (110)<br>C need_attr root_label (104)<br>C need_attr empty_labels (20) |
| architecture → hierarchy | B not_expressible (344)<br>C need_attr root_label (232)<br>C need_rel hierarchy (106)<br>C need_attr empty_labels (56) |
| architecture → layered_stack | C need_rel order (413)<br>B not_expressible (395)<br>B component_in_no_layer (299)<br>C need_rel hierarchy (193)<br>C need_attr empty_labels (56) |
| architecture → list | B not_expressible (702)<br>C need_attr empty_labels (56) |
| cycle → list | B not_on_single_path(branch/loop) (300)<br>B not_expressible (45)<br>C need_attr empty_labels (11) |
| cycle → timeline | B not_on_single_path(branch/loop) (300)<br>C need_attr time_for_all (300)<br>B not_expressible (45)<br>C need_attr empty_labels (11) |
| cycle → hierarchy | B not_expressible (345)<br>C need_attr root_label (147)<br>C need_attr empty_labels (11) |
| cycle → flowchart | C need_attr empty_labels (11) |
| matrix → list | B not_expressible (1068)<br>C need_attr empty_labels (39) |
| matrix → bar_chart | ✗ cells_not_numeric (285)<br>B not_expressible (2) |
| bar_chart → pie_chart | C need_rel part_whole (98)<br>✗ percent_sum_over_100 (62)<br>info values_estimated (56)<br>B only_one_series_fits (52)<br>✗ categories_are_time (48)<br>✗ negative_values (29) |
| bar_chart → line_chart | C need_rel order (134)<br>info values_estimated (86)<br>C need_attr empty_labels (44)<br>C need_attr null_values (37) |
| pie_chart → bar_chart | C need_attr empty_labels (109)<br>C need_attr null_values (37)<br>info values_estimated (10)<br>info slices[1].value derivable as 100 - sum(others) (5)<br>info slices[3].value derivable as 100 - sum(others) (3)<br>info slices[5].value derivable as 100 - sum(others) (1) |
| pie_chart → line_chart | B not_expressible (200)<br>C need_rel order (200)<br>C need_attr empty_labels (109)<br>C need_attr null_values (37)<br>info values_estimated (10)<br>info slices[1].value derivable as 100 - sum(others) (5) |
| line_chart → bar_chart | info values_estimated (180)<br>C need_attr empty_labels (8) |
| line_chart → pie_chart | ✗ series_over_ordered_x (200) |
