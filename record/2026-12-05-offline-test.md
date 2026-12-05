# 2026-12-05 斷網實測（baseline）

- 方式：`HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`、`uv run --offline`，強制只用本機快取，不連 HuggingFace 也不連 PyPI。
- 指令：`uv run --offline python transcribe.py data/V_Lf2Jgoljg.wav --model models/breeze-asr-25-ct2 --out out/offline-test --diarize --language zh`
- 結果：Breeze-ASR-25 + pyannote 3.1 全程成功，MER 28.65%，和連網時一樣。9 分鐘音訊，辨識 141 秒，含語者分離共 282 秒。
- 限制：沒有實際拔網路線；只驗證了程式不會去下載東西。候選模型沒有測。
- 新機器第一次仍需連網：`uv sync`、登入 HF、下載模型。之後可離線。
