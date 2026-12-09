# index/ — 中間資料與結果索引

此資料夾存放整條流程產生的表格與紀錄：
LecSlides-370K → 領域分類 → 篩出含圖片段 → VLM 切圖 → 去重 → 目標類型 → 轉換標記 → 1,000 張測試集（v2）→ 預標註 → OCR 與檢索索引。
所有 CSV 都是 UTF-8 with BOM（`utf-8-sig`），可直接用 Excel 開啟；`.jsonl` 每行一筆 JSON。
第 1–4 步與舊版測試集的程式在 `../scripts/`；轉換標記、測試集 v2、預標註與 OCR 的程式在 `../data_pipeline/`、`../eval/`，
設定在 `../configs/`（指令見根目錄 README）。

- **領域代號**：`cs` = Computer Science & Information Technology（`computer_science_information_technology`），`business` = Business & Management（`business_management`）。
- **座標**：bbox 一律以 0–1000 正規化（左上角為 (0,0)，右下角為 (1000,1000)），對應原始投影片。

## 檔案結構

```
index/
├── segments.jsonl                       # 第 1 步：片段索引（每片段一行）
├── index.csv                            # 第 1 步：索引表（每個 QA 一列）
├── courses.jsonl                        # 第 1 步：課程層級彙整（第 2 步的輸入）
├── course_domains_ollama.jsonl          # 第 2 步：LLM 領域分類原始紀錄
├── course_domains.csv                   # 第 2 步：課程 → 領域（最終版）
├── classify_ollama.log                  # 第 2 步：執行紀錄
├── figure_segments.csv                  # 第 3 步：每個片段是否含圖
├── figure_stats.csv                     # 第 3 步：各領域含圖片段統計
├── figures_<slug>.jsonl                 # 第 4 步：每張投影片的 VLM 偵測與複核紀錄
├── figures_<slug>_regions.csv           # 第 4 步：每個偵測區域一列（含保留/排除原因）
├── extract_figures_cs.log               # 第 4 步：CS 執行紀錄
├── extract_figures_business.log         # 第 4 步：Business 執行紀錄
├── figures_<slug>_dedup.csv             # 去重：近似重複群組
├── review_cs.csv                        # 人工抽查標記（CS，380 張）
├── target_figures_cs.csv                # 目標類型（CS，去重後代表圖）
├── target_figures_business.csv          # 目標類型（Business，去重後代表圖）
├── conversion_feasibility*.{csv,md}     # 舊版 A/B/C 轉換判定（已被 feasibility_v3/ 取代）
├── feasibility_v3/                      # S01.5：三種轉換標記＋與舊判定的差異
├── testset_v2/                          # S02.2：1,000 張 Business 測試集（現行版本，tag testset-v2）＋預標註
├── pages/                               # S04.1：前後頁索引（neighbors.csv，不進 git）
├── ocr/                                 # S04.2–S04.4：OCR 頁面清單、figure_ocr、BM25 統計、抽查表
├── testset/                             # CS 測試集抽樣（人工流程用，舊版）
│   └── candidates.csv
├── testset_business/                    # Business 測試集抽樣
│   └── candidates.csv
├── testset_auto/                        # CS 測試集：模型自動篩選＋結構化標註（舊版）
│   ├── log.jsonl
│   ├── run.log
│   ├── finalize.log
│   ├── screening_log.csv
│   └── summary.md
└── testset_auto_business/               # Business 測試集：模型自動篩選＋TypeIR 標註（舊版，篩選紀錄已匯入 testset_v2）
    └── （同 testset_auto/）
```

`<slug>` 為 `computer_science_information_technology` 或 `business_management`。

`index.csv`、`segments.jsonl` 超過 GitHub 單檔 100 MB 上限，`pages/neighbors.csv` 可由程式重建，三者都不進 git；
各背景工作的 `.lock` 與 `.log` 也不進 git。

## 第 1 步：索引表（`scripts/build_index.py`）

| 檔案 | 筆數 | 內容 / 功用 |
|---|---|---|
| `segments.jsonl` | 114,716 片段 | 每個片段一行：`split`、`course_id`、`segment_id`（`<課程>_<首頁>-<末頁>`）、`slide_paths`（投影片路徑，已改為 `images/final_images/`）、`summary`、`qa`（該片段所有 QA 的清單）。 |
| `index.csv` | 365,279 列 | 長格式索引表，每個 QA 一列：`split, course_id, segment_id, slide_paths, n_slides, summary, qa_idx, qa_type, question, answer, explain, answer_length`。沒有 QA 的片段也會有一列（QA 欄位空白）。train 的 QA 沒有題型，`qa_type` 為空。 |
| `courses.jsonl` | 25,467 課程 | 每堂課一行：`course_id`、`splits`、`segment_ids`、`n_segments`、`concat_summary`（該課所有片段摘要串接），是第 2 步領域分類的輸入。 |

原始 JSON 沒有領域和 OCR 欄位（`scripts/inspect_fields.py` 已確認）；val 和 test 有 244 個完全相同的片段。

## 第 2 步：領域分類（`scripts/classify_domains_ollama.py`）

| 檔案 | 內容 / 功用 |
|---|---|
| `course_domains_ollama.jsonl` | 本地 qwen3.8:27b 對每堂課的分類原始輸出：`domain`（15 類之一）、`confidence`、`rationale`、`truncated`（摘要過長被抽樣）、`source`、`error`。可續跑。 |
| `course_domains.csv` | 最終的課程 → 領域對照表（25,467 堂課），欄位同上。若日後作者釋出 `author_domains.csv`，會以作者標籤覆蓋。 |
| `classify_ollama.log` | 分類執行紀錄。 |

## 第 3 步：篩出含圖片段（`scripts/filter_figures.py`）

| 檔案 | 內容 / 功用 |
|---|---|
| `figure_segments.csv` | 每個片段一列：`domain`、`has_figure`（摘要/QA 是否提到 chart、diagram、table、map）、`figure_types`、`evidence`（命中的關鍵字）、`qa_types`、`n_slides`、`slide_paths`。第 4 步只處理目標領域中 `has_figure=1` 的片段。 |
| `figure_stats.csv` | 各領域的課程數、片段數、含圖片段數與比例，以及各圖類（chart/diagram/table/map/image）的片段數。 |

## 第 4 步：VLM 切圖與分類（`scripts/extract_figures.py`、`scripts/vlm_regions.py`）

| 檔案 | 內容 / 功用 |
|---|---|
| `figures_<slug>.jsonl` | 每張投影片一行：`slide`、`slide_path`、`segment_id`、`course_id`、`split`、`regions`。每個 region 含 `category`、`bbox`、`description`、`keep`、`area`、`verify_category`／`verify_reason`（裁切後複核結果）、`crop_path`、`status`。可續跑，也是重建裁切圖的依據（`scripts/rebuild_crops.py`）。 |
| `figures_<slug>_regions.csv` | 上檔攤平成每個區域一列（`--report` 產生，已依 `slide_path` 去除 val/test 重複）。`status` 為 `kept`、`excluded:<類別>`（第一次偵測就排除，例如 photo、web_screenshot、too_small）或 `excluded_by_verify:<類別>`（複核時排除）。 |
| `extract_figures_cs.log`／`extract_figures_business.log` | 執行進度與錯誤（每 50 張一行）。 |

結果：CS 處理 55,926 張投影片、保留 42,239 個區域；Business 處理 54,813 張、保留 47,100 個區域。

## 去重與目標類型

| 檔案 | 程式 | 內容 / 功用 |
|---|---|---|
| `figures_<slug>_dedup.csv` | `dedup_crops.py --slug <slug>` | 每個保留區域一列：`dup_group`、`group_size`、`is_representative`（每組面積最大者為代表）、`dup_kind`（`unique`、`same_course_adjacent`、`same_course`、`cross_course`）、`dhash`（256-bit 感知雜湊）。只做標記，不刪檔。CS 42,239 → 39,405 組；Business 47,100 → 43,338 組。 |
| `review_cs.csv` | `make_review.py` | 人工抽查 CS 裁切圖的標記（每類 20 張，共 380 張）：`label` 為 ok、wrong_type、screenshot、photo、decorative、text、bad_crop，`true_cat` 為正確類型。 |
| `target_figures_cs.csv`／`target_figures_business.csv` | `select_targets.py [--domain business]` | 只保留 8 種目標類型的去重代表圖：hierarchy、architecture、flowchart、cycle、matrix、bar_chart、pie_chart、line_chart。`target_type` 為目標標籤，`category` 為原 VLM 類別，並附 bbox、`description`、`crop_path`、`slide_path`。CS 18,247 張；Business 24,058 張。 |

## 轉換標記：`feasibility_v3/`（`eval/feasibility_report.py`）

依 ver. 3.1 的三種標記重新判定舊自動測試集（CS、Business 各 1,000 張）每張圖對其轉換目標的可行性：
✗ 不可行（前置條件矛盾）、B 有損（有三元組遺失）、C 需推論（目標需要的屬性或關係不在來源中），B 與 C 可同時成立。
規則在 `configs/rules/feasibility.yaml`、謂詞對應在 `configs/phi_map.yaml`，判定說明與例子在 `docs/轉換標記標註說明.md`。

| 檔案 | 內容 / 功用 |
|---|---|
| `feasibility_v3.csv` | 每張圖一列：`figure_id`、`src`、`target`、`flag`（✗、A、B、C、B+C）、`feasible`／`lossy`／`needs`、遺失的三元組、`need_attr`（缺的欄位路徑）、`need_rel`、判定理由。 |
| `feasibility_v3_summary.md` | 來源 → 目標 × 標記的統計表。 |
| `feasibility_diff.csv`／`feasibility_diff.md` | 與舊 A/B/C 判定逐張比較，列出改變的圖與原因（例如舊判定在「假設是整體的一部分」下給 B 的 46 張長條 → 圓餅，現在有 42 張是需推論）。 |

根目錄的 `conversion_feasibility.csv`／`conversion_feasibility_summary.md` 是舊版 A/B/C 的結果，產生它的
`scripts/convert_feasibility.py` 已不在專案中，只留作比較用。

## 1,000 張測試集 v2：`testset_v2/`（現行版本）

依新配額從 Business 抽 1,000 張：flowchart 130、architecture 110、hierarchy 100、timeline／cycle／matrix／venn／bar_chart 各 90、
line_chart／pie_chart／table 各 70。每類依「類型內節點數三分位數」分 small／medium／large 三層，比例 4:4:2；每堂課最多 5 張；
架構圖排除元件超過 30 的圖；30% 的圖有完整標註 IR（`gold_ir = 1`）。版本是 git tag `testset-v2`。
程式：`data_pipeline/sample_testset.py`（分配）、`data_pipeline/prelabel.py`（篩選＋TypeIR 草稿）、`eval/screening_report.py`。

| 檔案 | 內容 / 功用 |
|---|---|
| `testset_manifest.csv` | 1,000 張入選圖，每張一列：`test_id`（`BM-<type>-###`）、`type`、`stratum_slot`（占用的配額層）、`stratum_actual`（圖本身所在的層；跨層補足時兩者不同）、`size`（節點數等大小指標）、`gold_ir`、`ir_status`（一律 `prelabel_draft`）、`schema_version`、課程與片段、bbox、`crop_path`、`slide_path`。 |
| `testset_prelabel.jsonl` | 1,000 張的 TypeIR 草稿（ir-1.0 格式，`typeir` 欄位）與 `provenance`（`status = prelabel_draft`、`is_gold = false`、`corrected_in = S06`）。不是標準答案，S06 人工修正後才是。 |
| `allocation.md` | 各類型各層的目標與已選數、分層切點、跨層補足說明，以及 manifest、prelabel、courses.txt 的 SHA-256。 |
| `courses.txt` | 測試集用到的 822 堂課（每行一個 course_id），S08.2 依此排除弱監督課程。 |
| `testset_courses.csv` | 每堂課的入選數與佇列數。 |
| `screening_queue.csv` | 尚待篩選的候選（現已清空）。 |
| `prelabel_log.jsonl` | 每張篩選過的圖一行（4,025 張；含從舊 `testset_auto_business/` 匯入的 1,950 筆）：VLM 篩選結果、TypeIR、驗證錯誤、重試、`decision`、每次呼叫的秒數與 token 數。可續跑。 |
| `screening_report.md` | 各類型淘汰原因、標註失敗原因、類型不符的實際類型、階層圖「多個父節點」失敗清單（36 張，附圖片與待填的人工判定欄）、時間軸通過率。 |

結果摘要：
- **分配**：11 類都達到配額。matrix 的兩個切點重合，medium 層不存在，因此由 small 層補 36 張。
- **篩選**：已篩選 4,025 張，保留率 53.6%。主要淘汰原因是模糊（17.6%）與裁切不良（15.3%）。
- **時間軸**：通過率 57.9%。
- **預標註**：本次 2,075 張，平均每張 3.5 秒。

## S04 OCR 與檢索：`pages/`、`ocr/`

程式：`data_pipeline/neighbors.py`、`ocr_batch.py`、`ocr_post.py`、`chunk_index.py`、`eval/ocr_review_sample.py`；
設定在 `configs/ocr.yaml`。每頁的 OCR 結果在專案根目錄的 `ocr/pages/<course_id>/<page_id>.json`（不進 git）。

| 檔案 | 內容 / 功用 |
|---|---|
| `pages/neighbors.csv` | 370,077 頁，每頁一列：`page_id`、`course_id`、`page_no`、`rank`、`prev_id`／`next_id`（同課程實際存在的前後頁，不是頁碼 ±1；24.7% 的頁前面有跳號）、`chunk_id`（所屬片段）、`gap_before`。 |
| `ocr/testset_pages.txt`／`testset_list.json` | 測試集 OCR 頁面清單：995 個圖所在頁＋1,801 個前後頁，共 2,796 頁。 |
| `ocr/testset_orient_pages.txt`／`testset_orient_list.json` | 含統計圖與時間軸的 319 頁，開文字方向分類重跑並逐行合併（取信心度較高者）。 |
| `ocr/testset_summary.json` | OCR 執行摘要：0 頁失敗、每頁 0.137 秒、GPU 峰值 13.0 GB、每頁行數與信心度分布、已知問題。 |
| `ocr/figure_ocr.jsonl` | 1,000 張測試集圖各一行：框選範圍內的 OCR 行（OCR 原始順序，每行有 `text`、`text_norm`、`conf`、頁面與裁切圖座標的 bbox）、各信心度級距的行數、`noisy_page`；表格圖另有 `grid`（依列與欄重建的格子）。給 λ₃ 覆蓋率與補全使用。 |
| `ocr/bm25_testset_stats.json` | BM25 索引統計：頁數、片段數、詞彙量、noisy 頁數與降權係數。 |
| `ocr/s04_4_review.md`／`s04_4_review.csv` | S04.4 人工抽查 35 頁（雙欄、低信心度、連字各 10 頁，表格 5 頁）：投影片、依閱讀順序的 text_norm、修復紀錄、原始 OCR 文字；csv 給抽查者填寫。 |
| `ocr/failures.jsonl` | 重試後仍失敗的頁（目前為空，不進 git）。 |

每頁 OCR JSON 的主要欄位：
- **原始 OCR**：`lines[i].text`、`conf`、`bbox`、`poly`，以及頁面層級的 `text`。
- **方向分類合併**：`lines[i].alt` 存另一次的辨識結果；`engine.merges` 記錄合併過哪些設定。
- **後處理**：`lines[i].text_norm` 與 `repairs`（連字或一般斷字修復）、`order`（XY-cut 閱讀順序）、`two_column`、`noisy_page`、頁面層級的 `text_norm`。

## 舊版 1,000 張測試集

以下是 v2 之前的版本，依舊的 7 類配額抽樣（flowchart、architecture、cycle、matrix、bar／pie／line，沒有 hierarchy、timeline、venn、table）。Business 的篩選紀錄已匯入 `testset_v2/prelabel_log.jsonl`。

### 抽樣：`testset/`、`testset_business/`（`make_testset.py sample [--domain business]`）

`candidates.csv`：每類依固定順序排列的候選清單，seed 2026，每堂課每類最多 2 張。
- `order`：抽樣順序。
- `batch`：1 為第一批（配額 × 1.2），0 為備用。
- `over_cap`：1 表示超過每課上限，排在最後。

`testset/` 同時是人工審查流程的工作目錄，該流程會另外產生 `screening.csv`、`screening_log.csv`、`final.csv`、`screening_summary.md`，目前尚未使用。

### 自動篩選與結構化標註：`testset_auto/`（CS）、`testset_auto_business/`（Business）（`auto_testset.py run|status|finalize [--domain business]`）

| 檔案 | 內容 / 功用 |
|---|---|
| `log.jsonl` | 每張處理過的候選一行（可續跑）：`screen`（模型判斷的真正類型、是否清楚、是否完整、是否太簡單、理由）、`annotation`（結構化 JSON / TypeIR）、`derived`（由結構推導的資訊，例如階層層級）、`retried`、`errors`、`decision`。 |
| `screening_log.csv` | 每張候選的最終決定：`keep`、`surplus`（多出、未使用）、`misclassified`、`not_figure`、`blurry`、`too_simple`、`bad_crop`、`annotation_failed`，以及模型判斷的類型與理由。論文資料集章節的依據。 |
| `summary.md` | 類型 × 刪除原因的統計表、原因定義、「太簡單」的結構規則與配額說明，可直接放進論文。 |
| `run.log`／`finalize.log` | 執行與定稿紀錄。 |

- **最終配額**：CS 為 flowchart 200、architecture 213、cycle 150、matrix 137、bar／pie／line 各 100。matrix 候選用盡，缺額轉給 architecture。Business 為 flowchart 200、architecture 200、cycle 150、matrix 150、bar／pie／line 各 100。
- **最終資料集位置**：不在本資料夾，而是在專案根目錄：`testset_auto_1000/`、`testset_auto_1000_annotations.jsonl`（CS，編號 `CS-A####`），以及 `testset_auto_business_1000/`、`testset_auto_business_1000_annotations.jsonl`（Business，編號 `BM-A####`）。兩者的結構化內容都存在 `typeir` 欄位。
- **標註來源**：全部由 qwen3.8:27b 自動產生，未經人工確認。
