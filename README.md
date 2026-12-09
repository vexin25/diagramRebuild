# diagramRebuild
## 專案結構（階段 0–1，ver. 3.1）

```
src/            ir/（schema.py：TypeIR ir-1.0 Pydantic schema；triples.py）、convert/（feasibility.py、phi.py、graph.py）、common/（設定、種子、實驗紀錄）
data_pipeline/  sample_testset.py（分層抽樣測試集）、prelabel.py（篩選＋TypeIR 預標註草稿，背景執行）、recrop_testset.py（補裁測試集圖）、
                neighbors.py（S04.1 前後頁索引）、ocr_batch.py（S04.2 PaddleOCR 批次，背景執行）、
                ocr_post.py（S04.3 text_norm、閱讀順序、figure_ocr）、chunk_index.py（S04.3 BM25 檢索）
eval/           feasibility_report.py（重跑轉換標記＋新舊差異）、screening_report.py（測試集篩選報告）、ocr_review_sample.py（S04.4 抽查表）
configs/        default.yaml、testset.yaml、prelabel.yaml、ocr.yaml、schema/（匯出的 JSON Schema）、category_map.yaml、phi_map.yaml、rules/feasibility.yaml、feasibility_report.yaml
docs/           轉換標記標註說明.md
tests/          單元測試
scripts/        前期流程（索引、領域分類、切圖、去重、舊版測試集）
```

每支程式都讀 `configs/*.yaml`（可用 `extends:` 繼承 `default.yaml`，或用 `--set key=value` 覆寫），並固定隨機種子。
每次執行會在 `runs/<時間>_<名稱>/` 記下完整設定、git commit 與結果指標；裝了 mlflow 並把 `tracking.backend` 設為 `mlflow` 時改記到 MLflow。

```bash
.venv/bin/python -m unittest discover -s tests -t .        # 單元測試
.venv/bin/python -m eval.feasibility_report                # S01.5 → index/feasibility_v3/
.venv/bin/python -m data_pipeline.sample_testset           # S02.2 → index/testset_v2/
.venv/bin/python -m data_pipeline.sample_testset --check-counts   # S02.1 類別數量核對
.venv/bin/python -m src.ir.schema                          # 匯出 TypeIR JSON Schema → configs/schema/
.venv/bin/python -m data_pipeline.prelabel import-legacy   # 舊 auto_testset 結果轉成 ir-1.0 匯入預標註紀錄
.venv/bin/python -m data_pipeline.prelabel trial --n 20    # 試跑：顯存與單張秒數
nohup .venv/bin/python -u -m data_pipeline.prelabel run > index/testset_v2/prelabel_run.log 2>&1 &   # 背景執行，可斷點續跑
.venv/bin/python -m data_pipeline.prelabel status          # 進度
.venv/bin/python -m data_pipeline.recrop_testset           # 補裁 crop_path 不存在的測試集圖（--check 只檢查）
.venv/bin/python -m eval.screening_report                  # → index/testset_v2/screening_report.md
.venv/bin/python -m data_pipeline.neighbors                # S04.1 → index/pages/neighbors.csv
```

測試集 v2 的版本是 git tag `testset-v2`，manifest 的 SHA-256 記在 `index/testset_v2/allocation.md`；
`index/testset_v2/courses.txt` 是測試集的課程清單，S08.2 依此排除弱監督課程。

OCR（S04.2）用另一個 Python 3.13 環境 `.venv-ocr`（PaddlePaddle 還沒有 Python 3.14 的 wheel）：

```bash
.venv/bin/uv venv .venv-ocr --python 3.13
.venv/bin/uv pip install --python .venv-ocr/bin/python paddlepaddle-gpu==3.4.0 \
    --index-url https://www.paddlepaddle.org.cn/packages/stable/cu129/ --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
.venv/bin/uv pip install --python .venv-ocr/bin/python paddleocr pyyaml
.venv-ocr/bin/python -m data_pipeline.ocr_batch build-list        # 測試集頁＋同課程實際存在的前後頁 → index/ocr/testset_pages.txt
.venv-ocr/bin/python -m data_pipeline.ocr_batch trial --n 30      # 試跑：顯存與每頁秒數
nohup .venv-ocr/bin/python -u -m data_pipeline.ocr_batch run > index/ocr/ocr_run.log 2>&1 &   # 背景執行，可斷點續跑
.venv-ocr/bin/python -m data_pipeline.ocr_batch build-list --list testset_orient   # 統計圖與時間軸頁
.venv-ocr/bin/python -m data_pipeline.ocr_batch run --list testset_orient          # 開文字方向分類重跑，逐行取信心度較高者合併
.venv-ocr/bin/python -m data_pipeline.ocr_batch status
```

每頁輸出 `ocr/pages/<course_id>/<page_id>.json`（text、每行的 bbox 與 conf），不進 git。已有 JSON 的頁會跳過；
失敗的頁先重試，仍失敗就記在 `index/ocr/failures.jsonl`，下次執行再試。

```bash
.venv/bin/python -m data_pipeline.ocr_post        # S04.3：每頁加 text_norm（修復連字/斷字）、order（XY-cut）、two_column；產生 index/ocr/figure_ocr.jsonl
.venv/bin/python -m data_pipeline.chunk_index build
.venv/bin/python -m data_pipeline.chunk_index search "customer journey" --chunk 10009_035-052 --neighbors
.venv/bin/python -m eval.ocr_review_sample        # S04.4 抽查 30 頁 → index/ocr/s04_4_review.{md,csv}
```

原始 OCR 的 `text` 與每行的 `text`/`conf`/`bbox` 不會被 ocr_post 改動；比對與檢索一律用 `text_norm`。
信心度分級（`configs/ocr.yaml` 的 `ocr_post.conf_tiers`）：BM25 與 λ₃ 覆蓋率用 ≥ 0.6（並去掉 ≤3 字元、數字字母混雜的片段），
attr_fill 證據用 ≥ 0.8；低於 0.5 的行占 30% 以上的頁標為 `noisy_page`，檢索分數乘 0.5。figure_ocr 不套用閱讀順序，
只留 bbox；表格圖另有依列與欄重建的 `grid`。文字比對一律用 `src/common/textmatch.py` 的 `match_text(a, b, mode)`
（標籤容許編輯距離 1，數字與日期須完全相符），λ₃ 覆蓋率（`src/verify/ocr_coverage.py`）與 attr_fill 證據
（`src/need/attr_fill.py` 的 `find_evidence`）都用它。程式介面：`ChunkIndex.load(cfg).search(query, chunk_id, include_neighbors)`。

`prelabel.py` 產生的 TypeIR 一律標為預標註草稿（`provenance.status = prelabel_draft`、`is_gold = false`），
不是標準答案，S06 人工修正後才是。中途停止（Ctrl-C 或 `kill <pid>`，pid 在 `index/testset_v2/prelabel.lock`）
會做完手上這張再結束；重跑會跳過紀錄裡已有的圖。
