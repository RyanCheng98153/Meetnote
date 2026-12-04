# 2026-12-03 ~ 12-04 離線語音模型評估與環境建置

## 目標
找一套可離線、能分辨會議中多位說話者、能處理中英夾雜的語音模型。

## 決定
- **ASR：Breeze-ASR-25**（MediaTek，Whisper 微調，台灣華語 + 中英夾雜），以 faster-whisper `int8_float16` 執行。
- **語者分離：pyannote/speaker-diarization-3.1**。
- 對照組：Whisper large-v3。FunASR 因輸出簡體、且 GPU 夠用，未採用。

## 硬體
RTX 4060 Laptop 8GB，驅動 555.97（CUDA 12.5）。ASR 跑完先釋放 VRAM 再做語者分離。

## 測試結果
| 測資 | 指標 | Breeze-ASR-25 | large-v3 | YouTube 自動字幕 |
|---|---|---|---|---|
| Hinton "Are we Creating Alien Beings?"（YouTube `JVuSYB9iqwo`，58 分，英文） | 錯誤率，對照 singjupost 逐字稿 | **6.60%** | 7.35% | 7.94% |
| 同上 | 轉錄時間 | 4.2 分 | 4.3 分 | — |
| 本子在隔壁「在牛津大學隨機抓教授起來答題」（`V_Lf2Jgoljg`，9 分，中英混） | 無可靠參考稿，人工檢視 | 英文保留原文、繁體 | **把英文翻成中文**、簡體 | zh-Hant 是英文字幕機翻，不可用 |
| 同上 | 轉錄時間 | 47 秒 | — | — |
| 同上 + 語者分離 | 總時間 | 91 秒（ASR 48 + 分離 43） | — | — |

語者分離輸出 5 位說話者；主持人（SPEAKER_04）與第一位教授（SPEAKER_02）的切換在人工抽查中正確。未做量化評分（沒有標註好的參考資料）。

## 踩過的坑
- `nvidia-cublas-cu12` 沒有 Windows wheel → 移除；`import torch` 放在 faster_whisper 之前，讓 ctranslate2 用 torch 內附的 CUDA DLL。
- torch 2.5 太舊，transformers 不能轉換模型 → 升到 2.6（cu124 index 最高到 2.6）。
- huggingface_hub 2.x 拿掉了 `huggingface-cli` 和 `use_auth_token` → 鎖定 `huggingface_hub<1.0`（0.36，登入用 `uv run hf auth login`）。
- pyannote.audio 4.x 需要 torch>=2.8，而 cu124 index 沒有 → 留在 pyannote 3.4。
- torch 2.6 預設 `weights_only` 載入 → pyannote checkpoint 需 `add_safe_globals`（見 transcribe.py）。
- yt-dlp 抓字幕偶爾遇到 HTTP 429，重跑即可。

## 檔案
- `transcribe.py`：ASR + `--diarize` 語者分離，輸出 `.txt` / `.json`。
- `compare.py`：混合錯誤率（中文以字、英文以單字），繁簡先統一。
- 模型與資料不進 git：`models/`、`data/`、`out/`。
