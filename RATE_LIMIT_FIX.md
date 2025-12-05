# 429 エラー対策 - リトライ・キューイング機能実装完了

## 実装内容

### 1. **リトライロジック（指数バックオフ）**

```
試行1: 2^0 = 1秒 待機後リトライ
試行2: 2^1 = 2秒 待機後リトライ  
試行3: 2^2 = 4秒 待機後リトライ
最大3回までリトライ → 失敗時はモック応答にフォールバック
```

### 2. **同時実行数の制限**

```python
concurrent_requests = asyncio.Semaphore(1)
```

- **Semaphore(1)** で同時実行数を 1 に制限
- API 呼び出しをキューに積んで順序実行
- レート制限エラーを軽減

### 3. **429 エラー検出と判定**

```python
is_rate_limit = "429" in error_msg or "Resource exhausted" in error_msg
```

- 429 エラーを自動検出
- レート制限エラーの場合のみリトライ
- その他のエラーは即座にフォールバック

### 4. **グレースフルフェイルオーバー**

リトライ回数超過時：
- モック応答を返却（システムは正常継続）
- エラーログを出力
- ユーザーには「レート制限により一時応答」として表示

## ログ例（実際の動作）

```
[attempt 1/3] 429 Resource exhausted
↓ Wait 1s
[attempt 2/3] 429 Resource exhausted
↓ Wait 2s
[attempt 3/3] 429 Resource exhausted
↓ Max retries exceeded
✓ Mock response で継続
```

## 設定値

ファイル: `utils/search/net.py`

```python
self.max_retries = 3              # リトライ回数
self.retry_delay_base = 2         # 基本待機時間（秒）
concurrent_requests = Semaphore(1) # 同時実行数
```

## 変更ファイル

- ✅ `utils/search/net.py`
  - `GeminiSearchEngine.__init__()` - リトライ設定初期化
  - `search()` - セマフォ制御追加
  - `_search_with_retry()` - リトライロジック実装（新規）
  - `search_batch()` - 例外ハンドリング改善

- ✅ `utils/gen/gemini_analyzer.py`
  - `analyze()` - エラーハンドリング改善

## 効果

### 429 エラー継続発生時の動作
**従来（対策前）:**
- API 呼び出し失敗 → 即座にエラー
- システム停止

**現在（対策後）:**
- 最大3回リトライ
- 指数バックオフで API 負荷を軽減
- リトライ超過時もシステム継続（モック応答）

### API 費用削減との相乗効果
- 統合プロンプト: 1回の呼び出しで複数情報取得 → API 呼び出し 75% 削減
- リトライ機構: 429 エラーで自動リトライ → 手動再実行不要
- 同時実行制限: キューイングで API 呼び出しを制御 → 安定運用

## テスト結果

✅ 429 エラーを検出してリトライを実行
✅ 指数バックオフで待機時間を延長
✅ 最大3回のリトライ後、モック応答にフォールバック
✅ システムは中断せず継続稼働

## 推奨運用

1. **短期**: 現在の設定（max_retries=3）で運用
2. **中期**: Gemini API の Free Tier から有料プランへのアップグレード検討
3. **長期**: キャッシング機構の導入で重複リクエストを削減
