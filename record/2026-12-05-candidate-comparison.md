# 2026-12-04 ~ 12-05 候選模型比較（baseline：Breeze-ASR-25 + pyannote 3.1）

## 目的
baseline 不拍板，加入 3 個語音辨識、3 個語者分離候選，用同樣兩部影片比較。限制：RTX 4060 8GB、完全離線。

## 測資與參考答案
- **Hinton**（YouTube `JVuSYB9iqwo`，58 分，英文）：參考稿＝singjupost 逐字稿。
- **本子在隔壁**（`V_Lf2Jgoljg`，9 分，中英夾雜，主持人＋4 位教授）：參考稿＝**OCR 影片燒進去的雙語字幕**（`candidates/ocr`）。
  規則：畫面有英文行＝當下講英文，取英文行；只有中文行時取中文行。
  - 字幕是剪輯後的版本，會略過語助詞或改寫，所以每個模型都有約 300 個「刪除」；**絕對值偏高，只看排名**。
- 指標：混合錯誤率 MER（中文以字、英文以單字，繁簡先統一），`compare.py`。

## 語音辨識結果
| 模型 | 本子 MER | Hinton MER | 本子耗時 | Hinton 耗時 | 峰值 VRAM | 授權 |
|---|---|---|---|---|---|---|
| **Breeze-ASR-25**（baseline） | **28.65%** | **6.60%** | 47 秒 | 4.2 分 | ~4 GB | Apache-2.0 |
| FireRedASR2-AED（半精度） | 31.74% | 12.02% | 3.7 分 | 48 分 | 6.9 GB | Apache-2.0 |
| Qwen3-ASR-1.7B | 41.47% | 9.55% | 2.4 分 | 10.2 分 | 7.7 GB | Apache-2.0 |
| SenseVoice-Small | 48.17% | 8.31% | 2.1 分* | 2.1 分 | 3.3 GB | FunASR 模型授權（需確認商用） |
| Whisper large-v3（對照） | 84.32% | 7.35% | — | 4.3 分 | ~4 GB | MIT |

\* 本子的 SenseVoice 時間含第一次下載模型。耗時都含載入模型。
- large-v3 在本子很差，是因為指定 `zh` 時會把英文翻成中文。
- Qwen3 對中英混合影片把整段判成 English，中文部分簡體且多處錯字。
- SenseVoice 中英影片刪除特別多（707）：VAD/事件偵測把部分片段當成音樂或略過。
- FireRed 全精度峰值 9.2 GB 超過顯卡，溢出後 9 分鐘音訊跑了 52 分；半精度降到 6.8 GB、3.7 分，抽查輸出與全精度相同。Hinton 仍要 48 分，太慢。

## 語者分離結果（沒有標註好的正確答案，只能看合理性）
| 模型 | 本子人數（正解≈5） | Hinton 人數 | Hinton 最大說話者占比 | 本子耗時 | Hinton 耗時 | 峰值 VRAM | 授權 |
|---|---|---|---|---|---|---|---|
| **pyannote 3.1**（baseline） | **5** | 9 | 93% | ~30 秒 | ~2 分 | ~2 GB | MIT |
| pyannote community-1 | **5** | 10 | 93% | 21 秒 | 2.5 分 | 1.7 GB | CC-BY-4.0 |
| DiariZen v2 | 6（多 1 個 1% 的小段） | 11 | 93% | 40 秒 | 4.5 分 | 3.2 GB（batch 8） | **CC BY-NC 4.0，不可商用** |
| Sortformer 4spk v2.1 | 4（上限，至少併掉 1 人） | 4 | 93% | 12–79 秒 | 24 秒 | 1–3.4 GB | NVIDIA Open Model |

- 本子：baseline 和 community-1 的人數與各人說話占比幾乎一樣（26/23/23/14/13 vs 26/25/21/14/14）。
- Hinton：四套都把約 93% 歸給 Hinton，差別在問答時段的小說話者。
- DiariZen 預設 batch 32 峰值 11.8 GB，改成 8 後 3.2 GB、40 秒。

## 建議
1. **語音辨識維持 Breeze-ASR-25**：兩部影片都最準，也最快、最省 VRAM。候選中沒有一個在任何一項贏過它。
2. **語者分離暫時維持 pyannote 3.1**：community-1 在這兩部影片結果幾乎相同，換過去要多一個 torch 2.8 環境，目前沒有可量化的好處。
   - DiariZen：無法商用，且在這兩部影片看不出優勢 → 不採用。
   - Sortformer：最多 4 人，會議場景不夠 → 不採用。
3. 這兩部影片都是**輪流講話、幾乎沒有重疊**，分不出語者分離的強弱。要比 community-1 / DiariZen，需要一段**多人、會插話**的真實會議錄音，並人工標記 2–3 分鐘的說話者。

## 環境（每個候選獨立 venv，在 `candidates/<名稱>/`）
| 候選 | torch | 備註 |
|---|---|---|
| qwen3-asr | 2.14 cu126 | `max_inference_batch_size=1`（batch 4 峰值 9 GB） |
| firered-asr2 | 2.10 cu126 | 官方 repo clone 在 `src/`，模型在 `pretrained_models/`；需加 `kaldi_native_fbank`、`peft`；`use_half=True` |
| sensevoice | 2.14 cu126 | funasr 1.4 |
| pyannote-community1 | 2.14 cu126 | pyannote.audio 4.2；HF 需同意 community-1 條款 |
| diarizen | 2.6 cu124 | 官方 repo（含 pyannote fork）在 `src/`；需 `add_safe_globals`；batch 8 |
| sortformer | 2.9.1 cu126 | nemo_toolkit 3.0；torch 與 torchaudio 要鎖同版，否則 `_torchaudio.pyd` 載入失敗 |
| ocr | — | rapidocr-onnxruntime，CPU |

驅動 555（CUDA 12.5）可以跑 cu126 的 torch，**不需要更新驅動**。

## 踩過的坑
- `run_all.ps1` 傳單一語言參數時被展開成字元（"English" → "E"），已用 `@(...)` 修正。
- OCR 去重原本用相似度 > 0.8，會把 "...that I don't know" / "...that you don't know" 誤合併；改成去標點後完全相同才合併。
