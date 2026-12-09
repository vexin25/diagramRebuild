# 測試集 v2 篩選報告

由 `python -m eval.screening_report` 依 `configs/prelabel.yaml` 產生。資料來源：`index/testset_v2/prelabel_log.jsonl`（每張圖取最新一筆紀錄），包含舊自動測試集匯入的篩選結果（`legacy_auto_testset`）與本次 Qwen 預標註（`prelabel`）。

## 1. 各類型的淘汰原因

百分比的分母是該類型已篩選的張數。「保留」是通過篩選且 TypeIR 通過 ir-1.0 驗證；架構圖另有「元件超過 30」的規則排除，保留後才套用，所以列在最後一欄。

| 類型 | 已篩選 | 保留 | 類型不符 | 不是圖 | 模糊 | 裁切不良 | 太簡單 | 標註失敗 | 規則排除 | 入選 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flowchart | 434 | 200 (46.1%) | 89 (20.5%) | 15 (3.5%) | 47 (10.8%) | 47 (10.8%) | 36 (8.3%) | 0 (0.0%) | 0 | 130 |
| architecture | 332 | 200 (60.2%) | 36 (10.8%) | 3 (0.9%) | 49 (14.8%) | 34 (10.2%) | 7 (2.1%) | 3 (0.9%) | 7 | 110 |
| hierarchy | 706 | 384 (54.4%) | 30 (4.2%) | 7 (1.0%) | 113 (16.0%) | 119 (16.9%) | 14 (2.0%) | 39 (5.5%) | 0 | 100 |
| timeline | 801 | 464 (57.9%) | 34 (4.2%) | 7 (0.9%) | 117 (14.6%) | 146 (18.2%) | 33 (4.1%) | 0 (0.0%) | 0 | 90 |
| cycle | 239 | 150 (62.8%) | 1 (0.4%) | 1 (0.4%) | 36 (15.1%) | 36 (15.1%) | 10 (4.2%) | 5 (2.1%) | 0 | 90 |
| matrix | 251 | 150 (59.8%) | 32 (12.7%) | 6 (2.4%) | 16 (6.4%) | 21 (8.4%) | 23 (9.2%) | 3 (1.2%) | 0 | 90 |
| venn | 339 | 176 (51.9%) | 12 (3.5%) | 5 (1.5%) | 53 (15.6%) | 74 (21.8%) | 19 (5.6%) | 0 (0.0%) | 0 | 90 |
| bar_chart | 235 | 110 (46.8%) | 0 (0.0%) | 1 (0.4%) | 49 (20.9%) | 60 (25.5%) | 12 (5.1%) | 3 (1.3%) | 0 | 90 |
| line_chart | 250 | 100 (40.0%) | 4 (1.6%) | 3 (1.2%) | 112 (44.8%) | 18 (7.2%) | 7 (2.8%) | 6 (2.4%) | 0 | 70 |
| pie_chart | 238 | 100 (42.0%) | 1 (0.4%) | 1 (0.4%) | 83 (34.9%) | 34 (14.3%) | 14 (5.9%) | 5 (2.1%) | 0 | 70 |
| table | 200 | 124 (62.0%) | 3 (1.5%) | 3 (1.5%) | 32 (16.0%) | 28 (14.0%) | 10 (5.0%) | 0 (0.0%) | 0 | 70 |
| **合計** | **4025** | **2158** (53.6%) | **242** (6.0%) | **52** (1.3%) | **707** (17.6%) | **617** (15.3%) | **185** (4.6%) | **64** (1.6%) | **7** | **1000** |

標註失敗的原因：

| 類型 | 多個父節點 | 超過 max_tokens | 其他驗證錯誤 | 呼叫失敗 |
|---|---:|---:|---:|---:|
| architecture | 0 | 0 | 3 | 0 |
| hierarchy | 35 | 4 | 0 | 0 |
| cycle | 0 | 0 | 5 | 0 |
| matrix | 0 | 0 | 3 | 0 |
| bar_chart | 0 | 0 | 3 | 0 |
| line_chart | 0 | 0 | 6 | 0 |
| pie_chart | 0 | 0 | 5 | 0 |

類型不符的圖，VLM 判斷的實際類型（前 5 名）：

| 類型 | 實際類型 |
|---|---|
| flowchart | other_diagram 40、architecture 24、cycle 13、hierarchy 10、pie_chart 1 |
| architecture | hierarchy 22、other_diagram 8、flowchart 3、matrix 1、bar_chart 1 |
| hierarchy | other_diagram 15、architecture 5、venn 4、table 3、timeline 2 |
| timeline | table 9、bar_chart 9、flowchart 7、other_diagram 4、matrix 2 |
| cycle | pie_chart 1 |
| matrix | other_diagram 14、other_chart 13、pie_chart 2、cycle 2、architecture 1 |
| venn | other_diagram 5、other_chart 3、pie_chart 1、matrix 1、hierarchy 1 |
| line_chart | bar_chart 4 |
| pie_chart | cycle 1 |
| table | bar_chart 3 |

## 2. 階層圖「多個父節點」失敗清單

共 36 張：VLM 產生的階層 IR 有節點出現兩個以上的父節點，違反樹狀結構，重試一次後仍失敗（其中 1 張重試時改為其他錯誤，例如超過 max_tokens），因此沒有進入測試集。請人工確認是否其實是架構圖（多對多連線）或其他圖。「人工判定」欄留空，填 architecture / hierarchy / other。

| # | 圖片 | 投影片 | 課程 | 多父節點 | VLM 篩選說明 | 人工判定 |
|---:|---|---|---|---|---|---|
| 1 | [10515_004_r0.png](../../crops/business_management/tree_hierarchy/10515_004_r0.png) | [10515_004](../../images/final_images/10515_004.jpg) | 10515 | n5 | Top-down tree structure showing market segments and sub-categories. | |
| 2 | [11956_015_r0.png](../../crops/business_management/tree_hierarchy/11956_015_r0.png) | [11956_015](../../images/final_images/11956_015.jpg) | 11956 | n8 | Top parent node connected to multiple child nodes. | |
| 3 | [12372_005_r0.png](../../crops/business_management/tree_hierarchy/12372_005_r0.png) | [12372_005](../../images/final_images/12372_005.jpg) | 12372 | n8 | Clear parent-child tree structure with multiple levels and branches. | |
| 4 | [12377_013_r0.png](../../crops/business_management/tree_hierarchy/12377_013_r0.png) | [12377_013](../../images/final_images/12377_013.jpg) | 12377 | n6 | Parent-child structure showing manufacturer distribution channels to customers. | |
| 5 | [12377_016_r0.png](../../crops/business_management/tree_hierarchy/12377_016_r0.png) | [12377_016](../../images/final_images/12377_016.jpg) | 12377 | n5 | Tree structure with parent-child branches. | |
| 6 | [12377_017_r0.png](../../crops/business_management/tree_hierarchy/12377_017_r0.png) | [12377_017](../../images/final_images/12377_017.jpg) | 12377 | n2 | Tree structure showing parent-child relationships between seller, product lines, and customers. | |
| 7 | [12575_003_r0.png](../../crops/business_management/tree_hierarchy/12575_003_r0.png) | [12575_003](../../images/final_images/12575_003.jpg) | 12575 | n11 | Top-down tree structure showing parent-child relationships. | |
| 8 | [12761_004_r0.png](../../crops/business_management/tree_hierarchy/12761_004_r0.png) | [12761_004](../../images/final_images/12761_004.jpg) | 12761 | n5 | Parent-child structure with arrows showing organizational relationships. | |
| 9 | [12910_016_r0.png](../../crops/business_management/tree_hierarchy/12910_016_r0.png) | [12910_016](../../images/final_images/12910_016.jpg) | 12910 | n21, n22, n23 | Clear parent-child structure with PMs, projects, and developers. | |
| 10 | [13050_020_r0.png](../../crops/business_management/tree_hierarchy/13050_020_r0.png) | [13050_020](../../images/final_images/13050_020.jpg) | 13050 | n5 | Parent-child tree structure with objective branching into sub-tasks. | |
| 11 | [13395_011_r0.png](../../crops/business_management/tree_hierarchy/13395_011_r0.png) | [13395_011](../../images/final_images/13395_011.jpg) | 13395 | n5, n6, n7 | Pyramid structure showing parent-child relationships between safety components. | |
| 12 | [14251_012_r0.png](../../crops/business_management/tree_hierarchy/14251_012_r0.png) | [14251_012](../../images/final_images/14251_012.jpg) | 14251 | n3 | Boxes connected by arrows showing organizational structure and reporting lines. | |
| 13 | [14294_047_r0.png](../../crops/business_management/tree_hierarchy/14294_047_r0.png) | [14294_047](../../images/final_images/14294_047.jpg) | 14294 | n4, n9 | Tree structure with parent nodes branching to children. | |
| 14 | [1510_007_r2.png](../../crops/business_management/tree_hierarchy/1510_007_r2.png) | [1510_007](../../images/final_images/1510_007.jpg) | 1510 | n3, n4, n5, n6 | Tree structure with parent 'Effect' branching to causes. | |
| 15 | [15423_070_r0.png](../../crops/business_management/tree_hierarchy/15423_070_r0.png) | [15423_070](../../images/final_images/15423_070.jpg) | 15423 | n13 | Tree structure with parent-child relationships branching to a single root. | |
| 16 | [15983_000_r0.png](../../crops/business_management/tree_hierarchy/15983_000_r0.png) | [15983_000](../../images/final_images/15983_000.jpg) | 15983 | n4, n6 | Tree structure with parent-child branches. | |
| 17 | [16257_013_r0.png](../../crops/business_management/tree_hierarchy/16257_013_r0.png) | [16257_013](../../images/final_images/16257_013.jpg) | 16257 | n5 | Tree structure with parent-child relationships between modules. | |
| 18 | [17045_009_r0.png](../../crops/business_management/tree_hierarchy/17045_009_r0.png) | [17045_009](../../images/final_images/17045_009.jpg) | 17045 | n19 | Tree structure with parent-child branches from Industry. | |
| 19 | [17531_041_r0.png](../../crops/business_management/tree_hierarchy/17531_041_r0.png) | [17531_041](../../images/final_images/17531_041.jpg) | 17531 | n10, n27 | Tree structure with parent-child nodes and tiers. | |
| 20 | [18008_021_r0.png](../../crops/business_management/tree_hierarchy/18008_021_r0.png) | [18008_021](../../images/final_images/18008_021.jpg) | 18008 | n5 | Top-down parent-child structure connecting Ledger to entities and units. | |
| 21 | [18081_004_r0.png](../../crops/business_management/tree_hierarchy/18081_004_r0.png) | [18081_004](../../images/final_images/18081_004.jpg) | 18081 | n8 | Clear parent-child organizational structure with multiple levels. | |
| 22 | [1832_012_r0.png](../../crops/business_management/tree_hierarchy/1832_012_r0.png) | [1832_012](../../images/final_images/1832_012.jpg) | 1832 | n4 | Clear parent-child tree structure with goals, epics, and stories. | |
| 23 | [19858_020_r0.png](../../crops/business_management/tree_hierarchy/19858_020_r0.png) | [19858_020](../../images/final_images/19858_020.jpg) | 19858 | n10, n7 | Pyramid structure showing hierarchical levels of revenue management concepts. | |
| 24 | [19958_158_r0.png](../../crops/business_management/tree_hierarchy/19958_158_r0.png) | [19958_158](../../images/final_images/19958_158.jpg) | 19958 | n5, n6, n7 | Top-level categories branch down to specific sub-types. | |
| 25 | [23545_017_r0.png](../../crops/business_management/tree_hierarchy/23545_017_r0.png) | [23545_017](../../images/final_images/23545_017.jpg) | 23545 | n7 | Top-down parent-child structure with multiple branches. | |
| 26 | [2523_070_r0.png](../../crops/business_management/tree_hierarchy/2523_070_r0.png) | [2523_070](../../images/final_images/2523_070.jpg) | 2523 | n11, n12, n13, n14 | Nested groups (Tribe, Chapter, Squad) show parent-child structure. | |
| 27 | [3515_018_r0.png](../../crops/business_management/tree_hierarchy/3515_018_r0.png) | [3515_018](../../images/final_images/3515_018.jpg) | 3515 | n6 | Clear parent-child structure with top-down arrows connecting roles. | |
| 28 | [4104_013_r0.png](../../crops/business_management/tree_hierarchy/4104_013_r0.png) | [4104_013](../../images/final_images/4104_013.jpg) | 4104 | n12 | Boxes connected in a top-down parent-child tree structure. | |
| 29 | [570_053_r0.png](../../crops/business_management/tree_hierarchy/570_053_r0.png) | [570_053](../../images/final_images/570_053.jpg) | 570 | n6, n8 | Boxes represent roles connected by lines showing reporting structure. | |
| 30 | [6560_004_r0.png](../../crops/business_management/tree_hierarchy/6560_004_r0.png) | [6560_004](../../images/final_images/6560_004.jpg) | 6560 | n1 | Central leader with parent-child connections to workers and groups. | |
| 31 | [6560_008_r0.png](../../crops/business_management/tree_hierarchy/6560_008_r0.png) | [6560_008](../../images/final_images/6560_008.jpg) | 6560 | n2 | Org chart showing boss, leader, workers, and related groups. | |
| 32 | [6713_027_r0.png](../../crops/business_management/tree_hierarchy/6713_027_r0.png) | [6713_027](../../images/final_images/6713_027.jpg) | 6713 | n3 | Parent-child structure with top-level portfolio branching to lower levels. | |
| 33 | [6782_083_r0.png](../../crops/business_management/tree_hierarchy/6782_083_r0.png) | [6782_083](../../images/final_images/6782_083.jpg) | 6782 | n11 | Clear parent-child organizational structure with multiple levels. | |
| 34 | [7243_008_r0.png](../../crops/business_management/tree_hierarchy/7243_008_r0.png) | [7243_008](../../images/final_images/7243_008.jpg) | 7243 | n13 | Nested boxes show parent-child structure of marketing components. | |
| 35 | [8233_004_r0.png](../../crops/business_management/tree_hierarchy/8233_004_r0.png) | [8233_004](../../images/final_images/8233_004.jpg) | 8233 | n4 | Boxes connected by arrows showing parent-child grouping structure. | |
| 36 | [9004_010_r0.png](../../crops/business_management/tree_hierarchy/9004_010_r0.png) | [9004_010](../../images/final_images/9004_010.jpg) | 9004 | n6 | Boxes connected in a parent-child organizational structure. | |

另有 5 張第一次產生時有多個父節點，重試後通過驗證（重試可能硬把圖改成樹，建議一併確認）。標 ✓ 的已入選測試集：

| # | 圖片 | 投影片 | 課程 | 第一次的多父節點 | 入選 | 人工判定 |
|---:|---|---|---|---|---|---|
| 1 | [11585_049_r0.png](../../crops/business_management/tree_hierarchy/11585_049_r0.png) | [11585_049](../../images/final_images/11585_049.jpg) | 11585 | n2, n3 |  | |
| 2 | [17047_007_r2.png](../../crops/business_management/tree_hierarchy/17047_007_r2.png) | [17047_007](../../images/final_images/17047_007.jpg) | 17047 | n6 |  | |
| 3 | [19816_008_r1.png](../../crops/business_management/tree_hierarchy/19816_008_r1.png) | [19816_008](../../images/final_images/19816_008.jpg) | 19816 | n1, n3 |  | |
| 4 | [3910_045_r0.png](../../crops/business_management/tree_hierarchy/3910_045_r0.png) | [3910_045](../../images/final_images/3910_045.jpg) | 3910 | n2 |  | |
| 5 | [650_005_r0.png](../../crops/business_management/tree_hierarchy/650_005_r0.png) | [650_005](../../images/final_images/650_005.jpg) | 650 | n11, n12, n13, n14, n4, n5, n6, n7 |  | |

<details><summary>縮圖（失敗清單）</summary>

**1. 10515_004_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/10515_004_r0.png" width="420"><br>
**2. 11956_015_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/11956_015_r0.png" width="420"><br>
**3. 12372_005_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12372_005_r0.png" width="420"><br>
**4. 12377_013_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12377_013_r0.png" width="420"><br>
**5. 12377_016_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12377_016_r0.png" width="420"><br>
**6. 12377_017_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12377_017_r0.png" width="420"><br>
**7. 12575_003_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12575_003_r0.png" width="420"><br>
**8. 12761_004_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12761_004_r0.png" width="420"><br>
**9. 12910_016_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/12910_016_r0.png" width="420"><br>
**10. 13050_020_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/13050_020_r0.png" width="420"><br>
**11. 13395_011_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/13395_011_r0.png" width="420"><br>
**12. 14251_012_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/14251_012_r0.png" width="420"><br>
**13. 14294_047_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/14294_047_r0.png" width="420"><br>
**14. 1510_007_r2.png**<br><img src="../../crops/business_management/tree_hierarchy/1510_007_r2.png" width="420"><br>
**15. 15423_070_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/15423_070_r0.png" width="420"><br>
**16. 15983_000_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/15983_000_r0.png" width="420"><br>
**17. 16257_013_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/16257_013_r0.png" width="420"><br>
**18. 17045_009_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/17045_009_r0.png" width="420"><br>
**19. 17531_041_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/17531_041_r0.png" width="420"><br>
**20. 18008_021_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/18008_021_r0.png" width="420"><br>
**21. 18081_004_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/18081_004_r0.png" width="420"><br>
**22. 1832_012_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/1832_012_r0.png" width="420"><br>
**23. 19858_020_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/19858_020_r0.png" width="420"><br>
**24. 19958_158_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/19958_158_r0.png" width="420"><br>
**25. 23545_017_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/23545_017_r0.png" width="420"><br>
**26. 2523_070_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/2523_070_r0.png" width="420"><br>
**27. 3515_018_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/3515_018_r0.png" width="420"><br>
**28. 4104_013_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/4104_013_r0.png" width="420"><br>
**29. 570_053_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/570_053_r0.png" width="420"><br>
**30. 6560_004_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/6560_004_r0.png" width="420"><br>
**31. 6560_008_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/6560_008_r0.png" width="420"><br>
**32. 6713_027_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/6713_027_r0.png" width="420"><br>
**33. 6782_083_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/6782_083_r0.png" width="420"><br>
**34. 7243_008_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/7243_008_r0.png" width="420"><br>
**35. 8233_004_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/8233_004_r0.png" width="420"><br>
**36. 9004_010_r0.png**<br><img src="../../crops/business_management/tree_hierarchy/9004_010_r0.png" width="420"><br>

</details>

## 3. 時間軸的最終通過率

**通過率 57.9%**（保留 464 / 已篩選 801），全部類型平均 53.6%。

| 階段 | 張數 | 佔已篩選 |
|---|---:|---:|
| 母體（去重） | 866 | |
| 已篩選 | 801 | 100% |
| 篩選階段淘汰（類型不符、不是圖、模糊、裁切不良、VLM 判為太簡單） | 329 | 41.1% |
| 標註失敗 | 0 | 0.0% |
| 結構規則判為太簡單（≥3 events） | 8 | 1.0% |
| **保留（TypeIR 通過驗證）** | **464** | **57.9%** |
| 入選測試集（分層、每課上限後） | 90 | |

入選的時間軸依層分布：large 18、medium 36、small 36。
