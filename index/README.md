# index/ — 中間資料與結果索引

此資料夾存放整條流程（LecSlides-370K → 領域分類 → 篩出含圖片段 → VLM 切圖 → 去重 → 目標類型 → 1,000 張測試集）產生的表格與紀錄。
所有 CSV 都是 UTF-8 with BOM（`utf-8-sig`），可直接用 Excel 開啟；`.jsonl` 每行一筆 JSON。
產生各檔案的程式都在 `../scripts/`。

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
├── testset/                             # CS 測試集抽樣（人工流程用）
│   └── candidates.csv
├── testset_business/                    # Business 測試集抽樣
│   └── candidates.csv
├── testset_auto/                        # CS 測試集：模型自動篩選＋結構化標註
│   ├── log.jsonl
│   ├── run.log
│   ├── finalize.log
│   ├── screening_log.csv
│   └── summary.md
└── testset_auto_business/               # Business 測試集：模型自動篩選＋TypeIR 標註
    └── （同 testset_auto/）
```

`<slug>` 為 `computer_science_information_technology` 或 `business_management`。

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

## 1,000 張測試集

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

## 相關檔案（不在 index/ 內）

### 最終測試集（專案根目錄）

```
testset_auto_1000/                         # CS 1,000 張（CS-A####）
├── labels.csv                             # 每張圖一列：figure_id、file、target_type、篩選決定與理由、來源課程/投影片、bbox、crop_path、slide_path
├── flowchart/  CS-A####.png + CS-A####.json
├── architecture/ cycle/ matrix/ bar_chart/ pie_chart/ line_chart/   # 同上
testset_auto_1000_annotations.jsonl        # CS：全部 1,000 筆 JSON 合併成一檔
testset_auto_business_1000/                # Business 1,000 張（BM-A####），結構同上
testset_auto_business_1000_annotations.jsonl
preds/                                     # 任務一：各系統的預測（<name>.jsonl）與分數（<name>_scores.json）
```

每筆 JSON（`.json` 與 `_annotations.jsonl` 內容相同）的欄位：
- `figure_id`、`type`、`image`：編號、類型、PNG 路徑。
- `source`：`course_id`、`split`、`slide`、`slide_path`、`crop_path`、`bbox_0_1000`，可追溯回原投影片。
- `typeir`：結構化中間表示（TypeIR）。結構圖記錄節點、有向邊、分支條件、父子關係；統計圖記錄類別、數值、單位、數值來源（labeled／estimated）。
- `derived`：由 TypeIR 推導的資訊，例如階層層級、決策點數。
- `provenance`：標註者（qwen3.8:27b）、方法、是否重試。

**GitHub 上不含圖片**：`.gitignore` 排除了所有 `*.png`、`*.jpg`、`*.jpeg`，所以 repo 只有 JSON 與 CSV。PNG 可用 `labels.csv` 的 `slide_path` 加 bbox 從原投影片重新裁切（`scripts/vlm_regions.py` 的 `crop()`，pad=0.01）。

### 程式（`scripts/`）

| 程式 | 功用 |
|---|---|
| `auto_testset.py` | 自動篩選＋TypeIR 標註＋定稿，產生上述測試集。`run|status|finalize [--domain cs|business] [--limit N]`。 |
| `predict_structure.py` | 任務一：用 Ollama 上的 VLM 對測試集抽取結構，輸出 `preds/<name>.jsonl`。`--input crop`（裁切圖）或 `slide`（整張投影片並以紅框標出目標）。 |
| `eval_structure.py` | 任務一評分：結構圖算節點 F1、邊 F1、階層正確率、分支條件正確率；統計圖算相對誤差 ≤5%／≤10% 的比例、覆蓋率、類別 F1、單位正確率。`--selftest` 可自我檢查。 |
| `rebuild_crops.py` | 由 `figures_<slug>.jsonl` 重建遺失的裁切圖（目前其他程式都改成直接從投影片在記憶體中裁切，已不需要）。 |
