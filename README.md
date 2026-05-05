# voice-clone

[CosyVoice2](https://github.com/FunAudioLLM/CosyVoice) のゼロショット音声クローニングを使った TTS サーバー／CLI。
リファレンス音声（3〜5秒）を用意するだけで、任意のテキストをその声で読み上げる WAV を生成できる。

## 必要環境

- Python 3.10〜3.12
- [uv](https://docs.astral.sh/uv/)
- ffmpeg（m4a → wav 変換に使用）

## セットアップ

### 1. このリポジトリをクローン

```bash
git clone https://github.com/kazuhitogo/voice-clone.git
cd voice-clone
```

### 2. CosyVoice をクローン

`voice-clone/` ディレクトリ内で実行する:

```bash
git clone --recursive https://github.com/FunAudioLLM/CosyVoice.git
```

### 3. 依存関係をインストール

```bash
uv sync
```

### 4. モデルをダウンロード

```bash
uv run python -c "
from modelscope import snapshot_download
snapshot_download('iic/CosyVoice2-0.5B', local_dir='CosyVoice/pretrained_models/CosyVoice2-0.5B')
"
```

### 5. リファレンス音声を準備

クローンしたい声の音声ファイルを用意し、`reference_audio/` に配置する。

**条件:**
- 長さ: 3〜10秒（長すぎると精度が落ちる）
- 内容: BGM・雑音なし、声のみ（demucs 等で分離推奨）
- フォーマット: WAV 推奨。m4a 等は ffmpeg で変換する

```bash
# m4a → wav 変換例（24kHz モノラル）
ffmpeg -i reference_audio/your_voice.m4a -ar 24000 -ac 1 reference_audio/your_voice.wav
```

## 使い方

### CLI

`--ref-audio`（WAVファイルパス）と `--ref-text`（書き起こし）は必須。

```bash
# テキストを指定して生成
uv run python cli.py "こんにちは、本日はよろしくお願いいたします。" \
  --ref-audio reference_audio/your_voice.wav \
  --ref-text "リファレンス音声の書き起こしテキスト" \
  -o output.wav

# 生成後に再生（macOS）
uv run python cli.py "こんにちは" \
  --ref-audio reference_audio/your_voice.wav \
  --ref-text "リファレンス音声の書き起こしテキスト" \
  -o output.wav --play

# インタラクティブモード（モデルをロードしたまま連続生成）
uv run python cli.py -i --play \
  --ref-audio reference_audio/your_voice.wav \
  --ref-text "リファレンス音声の書き起こしテキスト"
```

### API サーバー

環境変数 `REFERENCE_AUDIO`（WAVファイルパス）と `REFERENCE_TRANSCRIPT`（書き起こし）を設定して起動する。

```bash
REFERENCE_AUDIO=reference_audio/your_voice.wav \
REFERENCE_TRANSCRIPT="リファレンス音声の書き起こしテキスト" \
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

`POST /api/speak` にリクエストを送ると WAV を返す:

```bash
curl -X POST http://localhost:8000/api/speak \
  -H "Content-Type: application/json" \
  -d '{"text": "こんにちは"}' \
  -o output.wav
```

## 注意事項

- 初回ロードは 10〜15 秒かかる（モデルが大きいため）
- 短すぎるテキスト（5文字以下）は音量が極端に小さくなる場合がある
- Apple Silicon（MPS）は CosyVoice2 の flow matching が数値的に壊れるため CPU で実行される
- リファレンス音声には本人の同意を得た音声のみ使用すること

## ライセンス

本リポジトリのコード（`main.py`, `cli.py` 等）は自由に使用・改変・再配布できる。

CosyVoice2 本体は [Apache License 2.0](https://github.com/FunAudioLLM/CosyVoice/blob/main/LICENSE)。
