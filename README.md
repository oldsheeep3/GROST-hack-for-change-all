# GROST - STT → 情報処理 → TTS / 表示情報システム

非同期処理対応のリアルタイム音声処理・情報検索・生成システム  
**国会発言を面白く要約！リアルタイムテキスト生成機能搭載**

## 📋 概要

音声入力(STT)から文字列を取得し、テキスト解析を行った後、複数の情報源から並行で情報を検索・処理し、音声出力(TTS)と配信画面へのリアルタイム配信を実現するシステムです。

### 🎯 主要機能
- ✅ **国会発言のリアルタイム要約**: 形式的な発言を面白く・伝わりやすく変換
- ✅ **重複回避機能**: 短時間で同じ内容を繰り返さない
- ✅ **カジュアル変換**: 堅い表現を親しみやすい言葉に自動変換
- ✅ **長文短縮**: 重要なポイントを抽出して80文字程度に要約
- ✅ **Webデバッグクライアント**: ブラウザからGUIで簡単にテスト
 - ✅ **Gemini API活用**: 補足説明・コメント生成にもGoogle Geminiを活用
 - ✅ **スポーツ実況＋AI解説**: 国会発言をスポーツ実況風＋AI補足・コメントでリアルタイム生成
 - ✅ **Gemini APIコンポーネント化**: Gemini問い合わせ部分は`GeminiCommentaryGenerator`として分離

## 🔄 処理フロー

```
入力（STT）
    ↓
テキスト解析（キーワード抽出、クエリタイプ判定）
    ↓
並行情報検索
├─ e-Gov法令検索（法律データ）
├─ 国会図書館API（国会議事録）
└─ Gemini検索（一般情報）
    ↓
テキスト生成（TTS用文章生成）
    ↓
配信情報生成（画面表示用TIPS/法令情報）
    ↓
出力
├─ TTS送信（WebSocket）
└─ 配信画面配信（WebSocket）
```

## 📥 入出力仕様

### 入力（STT）
センテンスごとの情報：

```json
{
    "text": "string",
    "timestamp": "ISO 8601形式の日時",
    "group": "グループID(整数)",
    "no": "セグメント番号(整数)"
}
```

### 出力1: TTS用テキスト
音声出力するテキスト：

```json
{
    "text": "string",
    "timestamp": "ISO 8601形式の日時",
    "group": "グループID(整数)",
    "no": "セグメント番号(整数)"
}
```

### 出力2: 配信画面情報
配信画面に表示する情報（WebSocket）：

```json
{
    "text": "string",
    "type": "TIPS | LAWDATA",
    "timestamp": "ISO 8601形式の日時",
    "limit": "有効期限(ISO 8601形式の日時)"
}
```

## 🏗️ システムアーキテクチャ

### コアモジュール

#### 1. **STT入力処理** 
📄 [`utils/getScript.py`](./utils/getScript.py)
- STTストリームを非同期で読み込み
- `ScriptSegment`: センテンスごとの情報構造
- `SpeechToTextHandler`: ストリーム管理

#### 2. **テキスト解析**
📄 [`utils/search/index.py`](./utils/search/index.py)
- キーワード抽出
- クエリタイプ判定（法律、法令、国会、一般）
- 信頼度計算
- 質問文・命令文の判定

#### 3. **情報検索層**

##### a) e-Gov法令検索
📄 [`utils/search/law.py`](./utils/search/law.py)
- **API**: https://laws.e-gov.go.jp/api/2/
- 法律データ検索
- 条文検索
- 非同期HTTP通信

##### b) 国会図書館API
📄 [`utils/search/law.py`](./utils/search/law.py)
- **API**: https://kokkai.ndl.go.jp/api/
- 発言単位検索（`/api/speech`）
- 会議単位検索（`/api/meeting_list`）
- キーワード・日付範囲・発言者検索対応

##### c) Gemini検索
📄 [`utils/search/net.py`](./utils/search/net.py)
- Google Gemini API統合
- 一般情報検索
- 補足説明・コメント生成（GeminiCommentaryGenerator経由）
- 非同期並行処理対応

#### 4. **テキスト生成**
📄 [`utils/gen/text.py`](./utils/gen/text.py)
- 検索結果からTTS用テキストを生成
- 法律データと国会議事録の複合生成
- 国会発言のスポーツ実況＋Gemini補足・コメント生成
- Gemini API問い合わせ部分は`GeminiCommentaryGenerator`でコンポーネント化
- エラーハンドリング

#### 5. **配信情報生成**
📄 [`utils/gen/info.py`](./utils/gen/info.py)
- TIPS情報生成
- 法令情報の要約生成
- WebSocket送信形式への変換

#### 6. **TTS出力処理**
📄 [`utils/sendScript.py`](./utils/sendScript.py)
- WebSocket経由でTTSサービスに送信
- 非同期バッチ送信対応
- メッセージキュー管理

#### 7. **統合パイプライン**
📄 [`main.py`](./main.py)
- `SpeechProcessingPipeline`: 全処理フロー統合
- ストリーム処理
- エラーハンドリング
- サービスライフサイクル管理

## 🚀 実装特性

### ✅ 非同期処理
- `asyncio`を使用した完全な非同期実装
- 複数APIの並行実行で高速化

### ✅ 実API統合
- 国会図書館API実装
- e-Gov法令検索API実装
- Google Gemini API対応

### ✅ スケーラビリティ
- 新しいデータソース追加容易な設計
- プラグイン型の検索エンジン

### ✅ 完全なロギング
- 各処理段階の詳細ログ
- デバッグ・運用に対応

## 📦 依存パッケージ

```
aiohttp==3.9.1                # 非同期HTTP通信
asyncio-contextmanager==1.0.1 # 非同期コンテキスト管理（※バージョン修正）
google-generativeai==0.3.0    # Google Gemini API
```

## 🔧 使用方法

### インストール
```bash
pip install -r requirements.txt
```

### 実行
```bash
python main.py
```

## 📊 API レファレンス

### 国会図書館API
- **ベースURL**: `https://kokkai.ndl.go.jp/api`
- **発言検索**: `/api/speech?any={keyword}&maximumRecords=100&recordPacking=json`
- **会議検索**: `/api/meeting_list?any={keyword}&maximumRecords=100&recordPacking=json`
- 詳細: https://kokkai.ndl.go.jp/api.html

### e-Gov法令検索API
- **ベースURL**: `https://laws.e-gov.go.jp/api/2`
- **法令検索**: `/laws?q={query}&pageSize=10`
- 詳細: https://laws.e-gov.go.jp/api/2/swagger-ui

## 🎯 今後の拡張

- [ ] リアルタイムWebSocket配信の実装
- [ ] キャッシング機構の追加
- [ ] レート制限の実装
- [ ] 複言語対応
- [ ] 音声フィードバック機構

## 📝 ライセンス

MIT License

## 📞 サポート

問題が発生した場合は、GitHubのIssueで報告してください。