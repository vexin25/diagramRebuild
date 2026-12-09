# 類型轉換前置條件判定（A/B/C）

由 `scripts/convert_feasibility.py` 產生。A = 無損；B = 有損（列出丟失的資訊）；C = 棄權（需推論或會改變語意）。
「缺口」是目標圖需要但 IR 中為空的資訊，不影響 A/B/C，留給脈絡補全（同頁＋上下頁）處理；
「阻斷缺口」（`!` 開頭，目前只有數值為 null）不補就畫不出來。

## cs（1000 張圖）

| 來源 → 目標 | n | A | B | C | 有缺口 | 阻斷缺口 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart → timeline | 200 | 24% | 73% | 4% | 95% | 0% |
| flowchart → cycle | 200 | 0% | 14% | 86% | 8% | 0% |
| flowchart → mindmap | 200 | 26% | 70% | 4% | 8% | 0% |
| architecture → mindmap | 213 | 13% | 62% | 24% | 69% | 0% |
| architecture → layered_stack | 213 | 5% | 51% | 45% | 60% | 0% |
| architecture → table | 213 | 8% | 66% | 25% | 15% | 0% |
| cycle → flowchart | 150 | 100% | 0% | 0% | 3% | 0% |
| cycle → step_list | 150 | 0% | 100% | 0% | 3% | 0% |
| cycle → mindmap | 150 | 0% | 100% | 0% | 51% | 0% |
| matrix → table | 137 | 100% | 0% | 0% | 16% | 0% |
| matrix → mindmap | 137 | 34% | 66% | 0% | 80% | 0% |
| matrix → grouped_bar | 137 | 1% | 0% | 99% | 1% | 0% |
| bar_chart → pie | 100 | 2% | 69% | 29% | 70% | 21% |
| bar_chart → line | 100 | 33% | 0% | 67% | 70% | 21% |
| bar_chart → table | 100 | 100% | 0% | 0% | 70% | 21% |
| pie_chart → bar | 100 | 100% | 0% | 0% | 66% | 22% |
| pie_chart → stacked_100_bar | 100 | 100% | 0% | 0% | 66% | 22% |
| pie_chart → treemap | 100 | 97% | 0% | 3% | 66% | 22% |
| pie_chart → table | 100 | 100% | 0% | 0% | 66% | 22% |
| pie_chart → line | 100 | 0% | 0% | 100% | 66% | 22% |
| line_chart → bar | 100 | 76% | 24% | 0% | 97% | 0% |
| line_chart → area | 100 | 34% | 66% | 0% | 97% | 0% |
| line_chart → table | 100 | 100% | 0% | 0% | 97% | 0% |
| line_chart → pie | 100 | 0% | 0% | 100% | 97% | 0% |

- 至少有一個 A 目標的圖：66.9%
- 至少有一個 A 或 B 目標的圖：94.1%

## business（1000 張圖）

| 來源 → 目標 | n | A | B | C | 有缺口 | 阻斷缺口 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart → timeline | 200 | 30% | 64% | 5% | 93% | 0% |
| flowchart → cycle | 200 | 0% | 10% | 89% | 2% | 0% |
| flowchart → mindmap | 200 | 37% | 58% | 5% | 2% | 0% |
| architecture → mindmap | 200 | 20% | 61% | 18% | 55% | 0% |
| architecture → layered_stack | 200 | 10% | 55% | 35% | 72% | 0% |
| architecture → table | 200 | 16% | 64% | 20% | 12% | 0% |
| cycle → flowchart | 150 | 100% | 0% | 0% | 4% | 0% |
| cycle → step_list | 150 | 0% | 100% | 0% | 4% | 0% |
| cycle → mindmap | 150 | 0% | 100% | 0% | 53% | 0% |
| matrix → table | 150 | 100% | 0% | 0% | 11% | 0% |
| matrix → mindmap | 150 | 27% | 73% | 0% | 85% | 0% |
| matrix → grouped_bar | 150 | 0% | 0% | 100% | 0% | 0% |
| bar_chart → pie | 100 | 5% | 50% | 45% | 36% | 16% |
| bar_chart → line | 100 | 32% | 0% | 68% | 36% | 16% |
| bar_chart → table | 100 | 100% | 0% | 0% | 36% | 16% |
| pie_chart → bar | 100 | 100% | 0% | 0% | 78% | 15% |
| pie_chart → stacked_100_bar | 100 | 100% | 0% | 0% | 78% | 15% |
| pie_chart → treemap | 100 | 99% | 0% | 1% | 78% | 15% |
| pie_chart → table | 100 | 100% | 0% | 0% | 78% | 15% |
| pie_chart → line | 100 | 0% | 0% | 100% | 78% | 15% |
| line_chart → bar | 100 | 96% | 4% | 0% | 95% | 0% |
| line_chart → area | 100 | 37% | 63% | 0% | 95% | 0% |
| line_chart → table | 100 | 100% | 0% | 0% | 95% | 0% |
| line_chart → pie | 100 | 0% | 0% | 100% | 95% | 0% |

- 至少有一個 A 目標的圖：71.6%
- 至少有一個 A 或 B 目標的圖：95.3%

## all（2000 張圖）

| 來源 → 目標 | n | A | B | C | 有缺口 | 阻斷缺口 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart → timeline | 400 | 27% | 69% | 4% | 94% | 0% |
| flowchart → cycle | 400 | 0% | 12% | 88% | 5% | 0% |
| flowchart → mindmap | 400 | 32% | 64% | 4% | 5% | 0% |
| architecture → mindmap | 413 | 17% | 62% | 22% | 62% | 0% |
| architecture → layered_stack | 413 | 7% | 53% | 40% | 65% | 0% |
| architecture → table | 413 | 12% | 65% | 23% | 14% | 0% |
| cycle → flowchart | 300 | 100% | 0% | 0% | 4% | 0% |
| cycle → step_list | 300 | 0% | 100% | 0% | 4% | 0% |
| cycle → mindmap | 300 | 0% | 100% | 0% | 52% | 0% |
| matrix → table | 287 | 100% | 0% | 0% | 14% | 0% |
| matrix → mindmap | 287 | 31% | 69% | 0% | 82% | 0% |
| matrix → grouped_bar | 287 | 1% | 0% | 99% | 0% | 0% |
| bar_chart → pie | 200 | 4% | 60% | 37% | 53% | 18% |
| bar_chart → line | 200 | 32% | 0% | 68% | 53% | 18% |
| bar_chart → table | 200 | 100% | 0% | 0% | 53% | 18% |
| pie_chart → bar | 200 | 100% | 0% | 0% | 72% | 18% |
| pie_chart → stacked_100_bar | 200 | 100% | 0% | 0% | 72% | 18% |
| pie_chart → treemap | 200 | 98% | 0% | 2% | 72% | 18% |
| pie_chart → table | 200 | 100% | 0% | 0% | 72% | 18% |
| pie_chart → line | 200 | 0% | 0% | 100% | 72% | 18% |
| line_chart → bar | 200 | 86% | 14% | 0% | 96% | 0% |
| line_chart → area | 200 | 36% | 64% | 0% | 96% | 0% |
| line_chart → table | 200 | 100% | 0% | 0% | 96% | 0% |
| line_chart → pie | 200 | 0% | 0% | 100% | 96% | 0% |

- 至少有一個 A 目標的圖：69.2%
- 至少有一個 A 或 B 目標的圖：94.7%

## 主要損失 / 棄權原因 / 缺口（all）

| 來源 → 目標 | B 損失 | C 原因 | 缺口 |
|---|---|---|---|
| flowchart → timeline | branches_linearised (221)<br>decision_conditions (117)<br>loops_dropped (88)<br>multiple_flows_split (73) | no_edges_no_order (17) | no_time_labels (376)<br>node_label_empty (19) |
| flowchart → cycle | chords_or_branches (46)<br>off_cycle_nodes (37)<br>decision_conditions (28) | no_main_loop (312)<br>loop_covers_<50%_nodes (38) | node_label_empty (19) |
| flowchart → mindmap | multi_parent_edges (180)<br>decision_conditions (107)<br>loops_dropped (88)<br>virtual_root_added (73) | no_edges_no_hierarchy (17) | node_label_empty (19) |
| architecture → mindmap | connections (255) | structure_is_only_connections (89) | root_label_missing (244)<br>label_empty (56) |
| architecture → layered_stack | connections (197)<br>ungrouped_components (136)<br>group_nesting (51) | <2_groups_no_layers (165) | layer_order_unknown (248)<br>label_empty (56) |
| architecture → table | connections (255)<br>group_nesting (51) | no_groups_no_columns (93) | label_empty (56) |
| cycle → flowchart | — | — | stage_label_empty (11) |
| cycle → step_list | loop_closure (300)<br>extra_edges (45) | — | stage_label_empty (11) |
| cycle → mindmap | stage_order (300)<br>extra_edges (45) | — | root_label_missing (147)<br>stage_label_empty (11) |
| matrix → table | — | — | cell_text_empty (39) |
| matrix → mindmap | 2d_axes_flattened (199) | — | root_label_missing (232)<br>cell_text_empty (39) |
| matrix → grouped_bar | — | cells_not_numeric (285) | row_col_label_empty (1) |
| bar_chart → pie | only_one_series_or_small_multiples (52)<br>tail_merged_into_other(>7) (48)<br>assume_parts_of_whole(absolute->share) (46)<br>one_pie_per_category(small_multiples) (17) | categories_are_time_not_parts (51)<br>pct_sum_not_100(multi_response?) (19)<br>negative_values (4) | values_estimated (86)<br>!values_null (37)<br>category_label_empty (4) |
| bar_chart → line | — | nominal_categories_line_implies_continuity (116)<br><3_categories_no_trend (19) | values_estimated (86)<br>!values_null (37)<br>category_label_empty (4) |
| bar_chart → table | — | — | values_estimated (86)<br>!values_null (37)<br>category_label_empty (4) |
| pie_chart → bar | — | — | slice_label_empty (109)<br>!values_null (37)<br>values_null_derivable(1=100-sum) (11)<br>values_estimated (10) |
| pie_chart → stacked_100_bar | — | — | slice_label_empty (109)<br>!values_null (37)<br>values_null_derivable(1=100-sum) (11)<br>values_estimated (10) |
| pie_chart → treemap | — | non_positive_values (4) | slice_label_empty (109)<br>!values_null (37)<br>values_null_derivable(1=100-sum) (11)<br>values_estimated (10) |
| pie_chart → table | — | — | slice_label_empty (109)<br>!values_null (37)<br>values_null_derivable(1=100-sum) (11)<br>values_estimated (10) |
| pie_chart → line | — | parts_of_whole_have_no_order (200) | slice_label_empty (109)<br>!values_null (37)<br>values_null_derivable(1=100-sum) (11)<br>values_estimated (10) |
| line_chart → bar | continuous_x_discretised (20)<br>series_x_not_aligned (13) | — | values_estimated (180)<br>y_axis_meaning_missing (47) |
| line_chart → area | overlapping_areas_or_implied_sum (125)<br>negative_area_ambiguous (11) | — | values_estimated (180)<br>y_axis_meaning_missing (47) |
| line_chart → table | — | — | values_estimated (180)<br>y_axis_meaning_missing (47) |
| line_chart → pie | — | series_over_x_not_parts_of_whole (200) | values_estimated (180)<br>y_axis_meaning_missing (47) |
