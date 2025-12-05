# Gemini API セットアップガイド

## 概要
このプロジェクトは Google Gemini API を使用して、国会発言を第三者視点で解説・分析します。API キーの設定方法を説明します。

## セットアップ手順

### 1. Gemini API キーの取得

1. [Google AI Studio](https://aistudio.google.com/app/apikey) にアクセス
2. 「API キーを作成」をクリック
3. 新しいプロジェクトを作成（または既存プロジェクトを選択）
4. 生成された API キーをコピー

### 2. env.py.local ファイルに設定

`/home/sheep/dev/GROST-hack-for-change-all/env.py.local` ファイルを編集して、API キーを設定します：

```python
gemini="YOUR_GEMINI_API_KEY_HERE"
```

**YOUR_GEMINI_API_KEY_HERE を実際の API キーで置き換えてください。**

例：
```python
gemini="AIzaSyAo58m5ei-tgzGnTL4MLFrBmlQf5fFN-FU"
```

### 3. env.py との関係

- `env.py` - デフォルト設定（リポジトリに含まれる）
- `env.py.local` - ローカル設定（Git に含まれない）

**セキュリティのため、`env.py.local` には実際の API キーを設定してください。**
この設定は `.gitignore` で保護されているため、誤ってリポジトリに公開されることはありません。

### 4. 自動的に読み込まれるファイル

以下のファイルで `env.py` から API キーが読み込まれ、環境変数に設定されます：

- `main.py`
- `run_with_debug.py`

システム起動時に自動的に `GEMINI_API_KEY` 環境変数が設定されます。

## 動作確認

API キーが正しく設定されているか確認するには：

```bash
cd /home/sheep/dev/GROST-hack-for-change-all
. venv/bin/activate

python << 'EOF'
import os
print(f"GEMINI_API_KEY: {os.getenv('GEMINI_API_KEY', 'Not set')[:20]}...")
EOF
```

## トラブルシューティング

### API キーが見つからない場合

システムはモック モードで動作します：
- エラーが表示されません
- モック応答が返されます
- 実際の API 処理は行われません

### API キーが無効な場合

以下が表示されます：
```
Gemini API error: ...
Mock response due to API error
```

この場合は以下を確認してください：
1. API キーが正しくコピーされているか
2. API キーの有効期限が切れていないか
3. Google AI Studio で API が有効化されているか

## 環境変数の設定方法（その他）

API キーを直接環境変数で設定することもできます：

```bash
# bash/zsh の場合
export GEMINI_API_KEY="YOUR_API_KEY"

# またはコマンド実行時に設定
GEMINI_API_KEY="YOUR_API_KEY" python run_with_debug.py
```

## セキュリティに関する注意

- **API キーを絶対にリポジトリにコミットしないでください**
- `env.py.local` は `.gitignore` に含まれています
- 本番環境では環境変数またはシークレット管理ツール（AWS Secrets Manager など）を使用してください
