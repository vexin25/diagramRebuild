# diagramRebuild
## 專案結構（階段 0–1，ver. 3.1）

```
src/            ir/（schema.py：TypeIR ir-1.0 Pydantic schema；triples.py）、convert/（feasibility.py、phi.py、graph.py）、common/（設定、種子、實驗紀錄）
data_pipeline/  sample_testset.py（分層抽樣測試集）、prelabel.py（篩選＋TypeIR 預標註草稿，背景執行）
eval/           feasibility_report.py（重跑轉換標記＋新舊差異）
configs/        default.yaml、testset.yaml、prelabel.yaml、schema/（匯出的 JSON Schema）、category_map.yaml、phi_map.yaml、rules/feasibility.yaml、feasibility_report.yaml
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
```

`prelabel.py` 產生的 TypeIR 一律標為預標註草稿（`provenance.status = prelabel_draft`、`is_gold = false`），
不是標準答案，S06 人工修正後才是。中途停止（Ctrl-C 或 `kill <pid>`，pid 在 `index/testset_v2/prelabel.lock`）
會做完手上這張再結束；重跑會跳過紀錄裡已有的圖。
