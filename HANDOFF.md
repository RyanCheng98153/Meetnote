# HANDOFF

短期交接：只放「現在狀態」和「下一步」。完成的事整理進 `record/` 後從這裡刪掉。
長期紀錄在 `record/`，一件事一個檔，檔名 `YYYY-MM-DD-主題.md`，寫完不再改。

_更新：2026-12-04_

## 現在狀態
- 離線轉錄流程可用：Breeze-ASR-25 + pyannote 3.1，在 RTX 4060 上跑通（見 `record/2026-12-04-speech-model-eval.md`）。
- 新機器重建：`uv sync` → `uv run hf auth login`（需先在 HF 同意 pyannote 兩個模型條款）→ 重新轉換 Breeze：
  `uv run ct2-transformers-converter --model MediaTek-Research/Breeze-ASR-25 --output_dir models/breeze-asr-25-ct2 --copy_files tokenizer.json preprocessor_config.json --quantization float16`
- 用法：`uv run python transcribe.py 音檔 --model models/breeze-asr-25-ct2 --language zh --diarize --out out/名稱`

## 待辦 / 未驗證
- [ ] 斷網實測：模型都已在本機快取，但沒有真的拔網路跑過（可設 `HF_HUB_OFFLINE=1` 測）。
- [ ] 中英混合沒有量化分數：可用影片燒進畫面的字幕做 OCR，當參考稿。
- [ ] 語者分離沒有量化分數；一句話跨兩人時只會標一個人（`assign()` 的 shortcut）。
- [ ] 用一段真實會議錄音試跑。
