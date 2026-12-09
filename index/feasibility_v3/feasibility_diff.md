# 舊 A/B/C → 新標記差異（S01.5）

舊版 C 是「棄權」，新版拆成 ✗（矛盾）與 C（需推論）；舊版的「缺口」現在計入 Need_attr，所以 A/B 會因缺口變成 C 或 B+C。

| 來源 → 目標 | n | 改變 | 轉移（舊→新：次數） |
|---|---:|---:|---|
| flowchart → timeline（舊 timeline） | 400 | 98% | B→B+C: 245, A→C: 108, B→C: 30, C→B+C: 10, C→C: 7 |
| flowchart → cycle（舊 cycle） | 400 | 16% | C→C: 295, B→B: 38, C→B: 30, C→✗: 21, B→A: 6, C→B+C: 4, B→B+C: 4, A→A: 2 |
| flowchart → hierarchy（舊 mindmap） | 400 | 98% | B→B+C: 225, A→C: 127, B→C: 31, C→C: 10, C→B+C: 7 |
| architecture → hierarchy（舊 mindmap） | 413 | 68% | B→B+C: 151, B→B: 104, C→B+C: 89, A→C: 39, A→A: 30 |
| architecture → layered_stack（舊 layered_stack） | 413 | 97% | B→B+C: 218, C→B+C: 154, A→C: 30, C→C: 11 |
| cycle → flowchart（舊 flowchart） | 300 | 4% | A→A: 289, A→C: 11 |
| cycle → list（舊 step_list） | 300 | 4% | B→B: 289, B→B+C: 11 |
| cycle → hierarchy（舊 mindmap） | 300 | 52% | B→B+C: 156, B→B: 144 |
| matrix → bar_chart（舊 grouped_bar） | 287 | 100% | C→✗: 285, A→B: 1, A→A: 1 |
| bar_chart → pie_chart（舊 pie） | 200 | 94% | C→✗: 65, B→B+C: 51, B→C: 43, B→✗: 21, A→A: 7, C→C: 6, B→A: 4, C→A: 2, C→B+C: 1 |
| bar_chart → line_chart（舊 line） | 200 | 15% | C→C: 134, A→A: 36, A→C: 29, C→A: 1 |
| pie_chart → bar_chart（舊 bar） | 200 | 69% | A→C: 138, A→A: 62 |
| pie_chart → line_chart（舊 line） | 200 | 100% | C→B+C: 200 |
| line_chart → bar_chart（舊 bar） | 200 | 17% | A→A: 166, B→A: 26, A→C: 6, B→C: 2 |
| line_chart → pie_chart（舊 pie） | 200 | 100% | C→✗: 200 |

## 不再判定的舊組合（目標不在新類型清單，或 φ_T 未定義）

- architecture → table: 413
- matrix → table: 287
- matrix → mindmap: 287
- bar_chart → table: 200
- pie_chart → stacked_100_bar: 200
- pie_chart → treemap: 200
- pie_chart → table: 200
- line_chart → area: 200
- line_chart → table: 200

## 規劃 S01.5 要確認的項目

- 長條 → 圓餅、舊版標為 B（`assume_parts_of_whole`）：46 筆，新版為需推論（C 或 B+C）：42 筆。
- 架構 → 分層堆疊：413 筆，圖層順序列入 Need_rel（order）：413 筆。
