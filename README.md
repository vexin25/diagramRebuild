# diagramRebuild

從課程投影片（LecSlides-370K）切出圖，解析成結構化的 TypeIR，再判斷能否轉成其他圖型、轉換時會遺失或需要補全哪些資訊。
目前進行到階段 0–1（依「階段 0–1 執行步驟 ver. 3.1」）：轉換標記定義、1,000 張測試集、預標註草稿、OCR 與檢索索引。

## 目前進度

| 步驟 | 內容 | 狀態 | 主要產出 |
|---|---|---|---|
| S00.1 | 專案結構、YAML 設定、種子、實驗紀錄 | 完成 | `configs/`、`src/common/`、`runs/` |
| S01 | 三種轉換標記（✗ 不可行、B 有損、C 需推論）、φ_T 對應、標註說明 | 完成 | `src/convert/`、`docs/轉換標記標註說明.md`、`index/feasibility_v3/` |
| S02 | 1,000 張 Business 測試集（11 類，分層抽樣） | 完成，tag `testset-v2` | `index/testset_v2/` |
| S10.1 | TypeIR ir-1.0 Pydantic schema（提前執行） | 完成 | `src/ir/schema.py`、`configs/schema/` |
| 預標註 | Qwen 篩選＋TypeIR 草稿（S06 人工修正前的草稿，不是標準答案） | 完成 | `index/testset_v2/testset_prelabel.jsonl` |
| S04.1–S04.3 | 前後頁索引、PaddleOCR、text_norm／閱讀順序／figure_ocr、BM25 | 完成（測試集頁） | `index/pages/`、`index/ocr/`、`ocr/pages/` |
| S04.4 | OCR 人工抽查 35 頁 | 待人工填寫 | `index/ocr/s04_4_review.{md,csv}` |

各資料檔的欄位與數字見 [index/README.md](index/README.md)。

## 專案結構

```
src/
  common/       config.py（YAML、extends、--set、種子）、tracking.py（runs/ 或 MLflow）、lock.py（背景工作鎖）、
                textmatch.py（match_text 文字比對）、ocr_text.py（OCR 行過濾、IR 文字抽取）
  ir/           schema.py（TypeIR ir-1.0）、triples.py（IR → 三元組）
  convert/      feasibility.py（轉換標記判定）、phi.py（φ_T 謂詞對應）、graph.py（線性化、主環、樹投影）
  verify/       ocr_coverage.py（λ₃ OCR 覆蓋率）
  need/         attr_fill.py（補全的證據比對；S12.2 再加檢索與抽取）
data_pipeline/  sample_testset.py（分層抽樣）、prelabel.py（篩選＋TypeIR 草稿）、recrop_testset.py（補裁測試集圖）、
                neighbors.py（S04.1）、ocr_batch.py（S04.2）、ocr_post.py（S04.3）、chunk_index.py（S04.3 BM25）
eval/           feasibility_report.py（轉換標記新舊比較）、screening_report.py（測試集篩選報告）、ocr_review_sample.py（S04.4 抽查表）
configs/        default.yaml、category_map.yaml、phi_map.yaml、rules/feasibility.yaml、feasibility_report.yaml、
                testset.yaml、prelabel.yaml、ocr.yaml、schema/（匯出的 JSON Schema）
docs/           轉換標記標註說明.md（S01.6）
tests/          單元測試
scripts/        前期流程（索引、領域分類、切圖、去重、舊版自動測試集），見 index/README.md
index/          中間資料與結果（說明在 index/README.md）
```

不進 git 的本機資料：`images/`（投影片）、`crops/`（裁切圖，可用 `recrop_testset` 重建）、`ocr/`（每頁 OCR JSON）、
`index/index.csv`、`index/segments.jsonl`、`index/pages/neighbors.csv`、`runs/`、各背景工作的 `.lock` 與 `.log`。

## 環境

- 主環境 `.venv`：Python 3.14，用於全部程式（OCR 批次除外）。
- OCR 環境 `.venv-ocr`：Python 3.13（PaddlePaddle 還沒有 3.14 的 wheel），只跑 `data_pipeline.ocr_batch`。
  系統沒有 `libgomp.so.1`，`configs/ocr.yaml` 的 `preload_libs` 會先載入 `.venv-ocr/lib/extra/` 裡指向 Ollama 附帶版本的連結。
- VLM：本機 Ollama `qwen3.8:27b`（RTX 4090 約用 19.6 GB）。

```bash
.venv/bin/python -m pip install uv
.venv/bin/uv python install 3.13
.venv/bin/uv venv .venv-ocr --python 3.13
.venv/bin/uv pip install --python .venv-ocr/bin/python paddlepaddle-gpu==3.4.0 \
    --index-url https://www.paddlepaddle.org.cn/packages/stable/cu129/ --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
.venv/bin/uv pip install --python .venv-ocr/bin/python paddleocr pyyaml
mkdir -p .venv-ocr/lib/extra && ln -sf /usr/local/lib/ollama/libgomp.so.1 .venv-ocr/lib/extra/libgomp.so.1
```

## 設定與實驗紀錄

每支程式都讀 `configs/*.yaml`：可用 `extends:` 繼承 `default.yaml`，也可用 `--set key=value` 覆寫，並固定隨機種子（2026）。
每次執行會在 `runs/<時間>_<名稱>/` 記下完整設定、git commit 與指標（`log_metrics()`）；
裝了 mlflow 並把 `tracking.backend` 設為 `mlflow` 時改記到 MLflow。

```bash
.venv/bin/python -m unittest discover -s tests -t .        # 單元測試（88 個）
```

## 執行方式

### S01 轉換標記

```bash
.venv/bin/python -m eval.feasibility_report                # 重跑轉換標記＋與舊 A/B/C 比較 → index/feasibility_v3/
.venv/bin/python -m src.ir.schema                          # 匯出 TypeIR JSON Schema → configs/schema/
```

### S02 測試集與預標註

```bash
.venv/bin/python -m data_pipeline.sample_testset --check-counts   # S02.1 類別數量核對
.venv/bin/python -m data_pipeline.sample_testset --config configs/prelabel.yaml   # S02.2 分配 → index/testset_v2/
.venv/bin/python -m data_pipeline.prelabel import-legacy   # 舊 auto_testset 結果轉成 ir-1.0 匯入
.venv/bin/python -m data_pipeline.prelabel trial --n 20    # 試跑：顯存與單張秒數
nohup .venv/bin/python -u -m data_pipeline.prelabel run > index/testset_v2/prelabel_run.log 2>&1 &   # 背景執行，可斷點續跑
.venv/bin/python -m data_pipeline.prelabel status          # 進度
.venv/bin/python -m data_pipeline.recrop_testset           # 補裁 crop_path 不存在的測試集圖（--check 只檢查）
.venv/bin/python -m eval.screening_report                  # 淘汰原因、階層圖多父節點清單、時間軸通過率
```

- 測試集版本是 git tag `testset-v2`，manifest 的 SHA-256 記在 `index/testset_v2/allocation.md`。
- `index/testset_v2/courses.txt` 是測試集的課程清單，S08.2 依此排除弱監督課程。
- `prelabel.py` 產生的 TypeIR 一律標為預標註草稿（`provenance.status = prelabel_draft`、`is_gold = false`），S06 人工修正後才是標準答案。
- 背景執行中途停止（Ctrl-C 或 `kill <pid>`，pid 在 `index/testset_v2/prelabel.lock`）會做完手上這張再結束；重跑會跳過已處理的圖。

### S04 OCR 與檢索

```bash
.venv/bin/python -m data_pipeline.neighbors                                         # S04.1 前後頁索引
.venv-ocr/bin/python -m data_pipeline.ocr_batch build-list                          # 測試集頁＋同課程實際存在的前後頁
.venv-ocr/bin/python -m data_pipeline.ocr_batch trial --n 30                        # 試跑
nohup .venv-ocr/bin/python -u -m data_pipeline.ocr_batch run > index/ocr/ocr_run.log 2>&1 &   # 背景執行，可斷點續跑
.venv-ocr/bin/python -m data_pipeline.ocr_batch build-list --list testset_orient    # 統計圖與時間軸頁
.venv-ocr/bin/python -m data_pipeline.ocr_batch run --list testset_orient           # 開文字方向分類重跑，逐行合併
.venv-ocr/bin/python -m data_pipeline.ocr_batch status
.venv/bin/python -m data_pipeline.ocr_post                                          # S04.3 text_norm、閱讀順序、figure_ocr
.venv/bin/python -m data_pipeline.chunk_index build
.venv/bin/python -m data_pipeline.chunk_index search "customer journey" --chunk 10009_035-052 --neighbors
.venv/bin/python -m eval.ocr_review_sample                                          # S04.4 抽查表（保留已抽的頁與已填內容）
.venv/bin/python -m eval.ocr_coverage_report                                        # λ₃ 分類型報告 → index/ocr/lambda3_report.md
```

- **OCR 結果**：每頁一個 `ocr/pages/<course_id>/<page_id>.json`，內有每行的 `text`、`conf`、`bbox`。已有 JSON 的頁會跳過；失敗的頁先重試，仍失敗就記在 `index/ocr/failures.jsonl`，下次執行再試。
- **文字方向**：統計圖與時間軸頁另外開 `use_textline_orientation` 重跑。兩次的偵測框相同，所以逐行保留信心度較高的辨識結果，另一個存在 `alt`。
- **text_norm**：`ocr_post` 會加上 `text_norm`（修復連字與斷字）、`order`（XY-cut 閱讀順序）、`two_column`、`noisy_page`。原始的 `text`、`conf`、`bbox` 不會被改動。比對與檢索一律用 `text_norm`。
- **信心度分級**（`configs/ocr.yaml` 的 `ocr_post.conf_tiers`）：
  - BM25 與 λ₃ 覆蓋率用 ≥ 0.6，並去掉 3 個字元以內、數字與字母混雜的片段。
  - attr_fill 的證據用 ≥ 0.8。
  - 信心度低於 0.5 的行占 30% 以上的頁標為 `noisy_page`，檢索分數乘以 0.5。
- **figure_ocr**：每張測試集圖在框選範圍內的 OCR 行。不套用閱讀順序，只保留 bbox；表格圖另有依列與欄重建的 `grid`。
- **文字比對**：一律用 `match_text(a, b, mode)`。標籤容許編輯距離 1，但短標籤與標籤內的數字必須相同；數字與日期必須完全相符，單位只寫在一側時仍算相符。
- **檢索介面**：`ChunkIndex.load(cfg).search(query, chunk_id, include_neighbors)`。
- **λ₃**（`src/verify/ocr_coverage.py` 的 `lambda3`）：只在結構圖上計算（7 種結構圖加表格），每一行都算進分母（只有 2 個字元以下、不含數字的片段不算）。OCR 行可以直接對上某段 IR 文字，也可以由同一個 IR 元素的相連欄位拼成（例如 label＋time），或是多個上下相鄰的片段拼回同一段 IR 文字（合起來至少涵蓋 80% 的字元、至少兩個字）。IR 文字收集所有印在圖上的欄位（label、time、value、unit、座標軸文字、格子與項目文字等），不收 id 與列舉值。統計圖的覆蓋率排除座標軸刻度，只放在 `index/ocr/lambda3_report.md` 當診斷用；刻度規則的定義與決定也記在那份報告裡。

## 待決事項

- **layered_stack 的層級順序**：目前一律算「需推論」，但 BM-A0203 的層級順序其實印在圖上（見標註說明第 7 節）。
- **階層圖提示詞**：36 張「多個父節點」失敗的圖待人工判定（`index/testset_v2/screening_report.md`）。若多數是說明框被 VLM 當成子節點，就在階層圖的提示詞加上「說明框、註解框不算節點」，`PROMPT_VERSION` 從 p2 升到 p3。
- **λ₃ 只算召回**：目前只檢查 OCR 文字有沒有被 IR 涵蓋，沒有檢查 IR 裡是否有圖上沒有的文字（IR 多寫或幻覺）。若之後確定做升級一，λ₃ 改為雙向的 F1（召回＋精確）。
- **OCR 已知限制**（記在 S04.4 抽查表）：p19（16340_011）的 1980、1982 讀成上下顛倒的字串，維持現狀；沿圓環彎曲排列的文字讀不到（例如 BM-cycle-046）。
