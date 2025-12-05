# Gemini API 呼び出し削減 - 実装完了

## 削減概要

### 変更前（6 回 → 現在）
1. **GeminiCommentaryGenerator.generate_supplement()** - 補足説明
2. **GeminiCommentaryGenerator.generate_commentary()** - コメント
3. **GeminiContentGenerator.generate_content_thinking()** - 発言分析
4. **GeminiContentGenerator.generate_colloquial()** - 口語化
5. **TextConverter.to_casual()** - カジュアル変換
6. **main.py search_with_gemini()** - 一般検索

**合計: 国会発言1件 = 約 4-5 回の API 呼び出し**

### 変更後（最高 3 回に削減）

#### 必須呼び出し: 1 回
```
GeminiAnalyzer.analyze() 
  ↓ 統合プロンプト（JSON形式）
  ├─ analysis: 発言の政治的分析
  ├─ casual: 一般視聴者向けの口語訳
  └─ info: 政治的背景・情報
```

#### オプション呼び出し: 0-2 回（必要に応じてのみ）
- `GeminiAnalyzer.get_supplement()` - 詳しい背景情報が必要な場合
- `GeminiAnalyzer.get_additional_commentary()` - 追加分析が必要な場合

#### 自由呼び出し
- `search_law_data()` - 国会議事録DB照会（制限なし）
- `search_parliament_records()` - 法令DB照会（制限なし）

**総削減: 約 60-75% のAPI呼び出し削減**

## 実装変更

### 新規作成
- ✅ `utils/gen/gemini_analyzer.py`
  - `GeminiAnalyzer.analyze()` - 統合分析（JSON形式で複数情報同時取得）
  - `GeminiAnalyzer.get_supplement()` - オプション背景情報
  - `GeminiAnalyzer.get_additional_commentary()` - オプション追加分析
  - `_extract_json()` - GeminiレスポンスからのJSON抽出

### 削除・削減
- ✅ `utils/gen/text_converter.py` - `to_casual()` メソッド削除
- ✅ `utils/gen/gemini_component.py` - 不要化（従来の実装は維持）

### 更新
- ✅ `utils/gen/text.py`
  - `generate_from_parliament_sentence()` の最適化
  - `GeminiContentGenerator` & `GeminiCommentaryGenerator` → `GeminiAnalyzer` に変更
  - 統合API呼び出しで複数情報を同時取得

## API呼び出しの流れ

### 従来（非効率）
```
発言入力
  ↓
[API呼び出し1] 発言分析
  ↓
[API呼び出し2] 口語化
  ↓
[API呼び出し3] 補足説明
  ↓
[API呼び出し4] コメント生成
  ↓
テキスト生成
```

### 現在（最適化）
```
発言入力
  ↓
[API呼び出し1] 統合分析（分析+口語訳+背景情報を同時取得）
  ↓
テキスト生成 ✅ 完了
  ↓
※ 必要に応じてのみオプション呼び出し
```

## JSON プロンプト形式

GeminiAnalyzer の統合プロンプトはJSON形式で複数情報を同時リクエスト：

```json
{
  "analysis": "発言の主なメッセージ・政治的狙いを分析",
  "casual": "一般視聴者向けのカジュアルな口語訳",
  "info": "この発言に関連する重要な政治的背景・情報"
}
```

このため、Gemini は複数の構造化情報を1回のAPI呼び出しで効率的に返却できます。

## テスト結果

✅ 統合分析の動作確認済み
✅ JSON抽出機能の動作確認済み
✅ モック・実API両モード対応
✅ エラーハンドリング実装済み

## 今後の運用

1. **国会議事録DB・法令DB** - 制限なく照会可能（Geminiコスト削減対象外）
2. **詳細分析が必要な場合** - `get_supplement()` または `get_additional_commentary()` を明示的に呼び出し
3. **プロンプト調整** - `GeminiAnalyzer` 内のテンプレートで簡単に変更可能

**推奨: 基本的には `analyze()` 1回で十分。追加が必要な場合のみオプション呼び出し**
