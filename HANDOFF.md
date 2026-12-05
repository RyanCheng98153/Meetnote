# HANDOFF

短期交接：只放「現在狀態」和「下一步」。完成的事整理進 `record/` 後從這裡刪掉。
長期紀錄在 `record/`，一件事一個檔，檔名 `YYYY-MM-DD-主題.md`，寫完不再改。

_更新：2026-12-05_

## 現在狀態
- **Baseline：Breeze-ASR-25 + pyannote 3.1**，仍是目前最佳組合（尚未拍板）。比較結果見 `record/2026-12-05-candidate-comparison.md`。
- 候選模型各自的環境在 `candidates/<名稱>/`（各有 `pyproject.toml` + `run.py`），彼此不影響 baseline。
- 全部重跑：`powershell -File candidates/run_all.ps1`（已有輸出會跳過）。
- 任意語音辨識 × 語者分離組合：`uv run python combine.py out/X.asr.json out/X.diar.json out/X.txt`。
- 評分：`uv run python compare.py 參考 輸出...`（中英影片參考稿：`data/V_Lf2Jgoljg.ocr.json`）。
- 新機器重建 baseline：`uv sync` → `uv run hf auth login`（HF 需同意 pyannote 3.1、segmentation-3.0、community-1 條款）→ 轉換 Breeze：
  `uv run ct2-transformers-converter --model MediaTek-Research/Breeze-ASR-25 --output_dir models/breeze-asr-25-ct2 --copy_files tokenizer.json preprocessor_config.json --quantization float16`

## 待辦 / 未驗證
- [ ] **語者分離還分不出高下**：需要一段多人、會插話的真實會議錄音，人工標記 2–3 分鐘說話者，再比 pyannote 3.1 / community-1 / DiariZen。
- [ ] OCR 參考稿是剪輯後字幕，錯誤率絕對值偏高；若要精確數字，需人工校對一段。
- [ ] **一句話跨兩人時切開（程式已改，未在真實資料驗證）**：`--diarize` 時開啟 word timestamps，`assign()` 逐字標說話者、在換人處切句；短於 0.5 秒的片段視為抖動併回鄰近片段。需在 GPU 機器重跑本子影片：確認 MER 是否仍為 28.65%（開 word timestamps 可能微幅改變辨識結果）、抽查切句位置。舊的 ASR json 沒有 `words`，`combine.py` 會沿用整句一個說話者。
