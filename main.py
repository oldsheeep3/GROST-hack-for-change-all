"""
非同期処理対応メインアプリケーション

処理フロー：
STT入力 → テキスト解析 → 情報検索（並行）→ テキスト生成 → 出力（TTS/配信画面）

統合API:
- 国会図書館API: https://kokkai.ndl.go.jp/api/
- e-Gov法令検索API: https://laws.e-gov.go.jp/api/2/
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional
import json
import os

# 環境変数設定
try:
    from env import gemini as gemini_api_key
    if gemini_api_key:
        os.environ["GEMINI_API_KEY"] = gemini_api_key
        logging.getLogger(__name__).debug("GEMINI_API_KEY loaded from env.py")
except ImportError:
    pass

from utils.getScript import get_script_stream, ScriptSegment, stt_handler
from utils.sendScript import initialize_tts, send_text_to_tts, shutdown_tts
from utils.search.index import analyze_script, AnalyzedQuery
from utils.search.net import initialize_gemini, search_with_gemini, shutdown_gemini
from utils.search.law import initialize_law_db, search_law_data, search_parliament_records, shutdown_law_db
from utils.gen.text import generate_law_response, generate_parliament_summary, GeneratedText
from utils.gen.info import generate_display_infos, DisplayInfo

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SpeechProcessingPipeline:
    """音声処理パイプライン（統合アプリケーション）"""

    def __init__(self):
        """初期化"""
        self.is_running = False
        logger.info("SpeechProcessingPipeline initialized")

    async def initialize(self) -> bool:
        """
        全サービスを初期化
        
        Returns:
            初期化成功フラグ
        """
        logger.info("Initializing all services")
        
        try:
            # TTS初期化
            await initialize_tts()
            
            # Gemini初期化
            await initialize_gemini()
            
            # 法律DB初期化
            await initialize_law_db()
            
            self.is_running = True
            logger.info("All services initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            return False

    async def shutdown(self) -> None:
        """
        全サービスをシャットダウン
        """
        logger.info("Shutting down all services")
        
        try:
            await shutdown_tts()
            await shutdown_gemini()
            await shutdown_law_db()
            self.is_running = False
            logger.info("All services shut down successfully")
        except Exception as e:
            logger.error(f"Shutdown error: {e}")

    async def process_script(self, script_segment: ScriptSegment) -> None:
        """
        スクリプトを処理するメインパイプライン
        国会発言の場合は即座に要約を生成
        
        Args:
            script_segment: STTから取得したスクリプトセグメント
        """
        logger.info(f"Processing script: {script_segment.text[:50]}...")
        
        # 国会発言センテンスとして即座に処理
        # 短時間で面白い要約を生成（重複回避あり）
        summary = await generate_parliament_summary(
            sentence=script_segment.text,
            speaker=None  # 必要に応じて発言者情報を追加
        )
        
        # 重複で生成されなかった場合はスキップ
        if summary is None:
            logger.info("Skipped: duplicate or meaningless content")
            return
        
        # TTSに即座に送信
        await send_text_to_tts(
            summary.text,
            script_segment.group,
            script_segment.no
        )
        logger.info(f"✅ 要約完了: {summary.text}")
        
        # バックグラウンドで詳細検索を実行（必要に応じて）
        # asyncio.create_task(self._background_search(script_segment))

    async def _background_search(self, script_segment: ScriptSegment) -> None:
        """
        バックグラウンドで詳細な情報検索を実行（オプション）
        
        Args:
            script_segment: スクリプトセグメント
        """
        try:
            # テキスト解析
            analyzed = self._analyze(script_segment.text)
            
            # 法令・議事録検索
            law_results, parliament_results, gemini_results = await self._search_information(
                analyzed.keywords,
                analyzed.query_type
            )
            
            # 配信画面用の詳細情報を生成
            if law_results or parliament_results:
                display_infos = await generate_display_infos(law_results, parliament_results)
                
                for info in display_infos:
                    websocket_message = self._format_websocket_message(info)
                    logger.info(f"📊 詳細情報: {json.dumps(websocket_message, ensure_ascii=False)[:100]}...")
        
        except Exception as e:
            logger.error(f"Background search error: {e}")

    async def process_script_detailed(self, script_segment: ScriptSegment) -> None:
        """
        詳細検索モード（元の処理フロー）
        
        Args:
            script_segment: STTから取得したスクリプトセグメント
        """
        logger.info(f"Processing script (detailed): {script_segment.text}")
        
        # ステップ1: テキスト解析
        analyzed = self._analyze(script_segment.text)
        
        # ステップ2: 情報検索（並行実行）
        law_results, parliament_results, gemini_results = await self._search_information(
            analyzed.keywords,
            analyzed.query_type
        )
        
        # ステップ3: テキスト生成
        tts_text = await self._generate_tts_text(
            script_segment.text,
            law_results,
            parliament_results,
            analyzed
        )
        
        # ステップ4: 配信情報生成
        display_infos = await generate_display_infos(law_results, parliament_results)
        
        # ステップ5: 出力（TTS & 配信画面）
        await self._output_results(
            script_segment,
            tts_text,
            display_infos
        )

    def _analyze(self, text: str) -> AnalyzedQuery:
        """
        テキストを解析
        
        Args:
            text: テキスト
            
        Returns:
            AnalyzedQuery: 解析結果
        """
        logger.info(f"Analyzing text: {text}")
        analyzed = analyze_script(text)
        logger.info(f"Analysis result - Type: {analyzed.query_type}, Keywords: {analyzed.keywords}")
        return analyzed

    async def _search_information(self, keywords: list, query_type: str) -> tuple:
        """
        情報を検索（並行実行）
        
        Args:
            keywords: キーワードリスト
            query_type: クエリタイプ
            
        Returns:
            (law_results, parliament_results, gemini_results) のタプル
        """
        logger.info(f"Searching information for: {keywords}")
        
        # 並行で3つの検索を実行
        law_results, parliament_results, gemini_results = await asyncio.gather(
            search_law_data(keywords),
            search_parliament_records(keywords),
            search_with_gemini(" ".join(keywords), keywords) if query_type == "general" else asyncio.sleep(0)
        )
        
        logger.info(f"Search completed - Laws: {len(law_results)}, Parliament: {len(parliament_results)}")
        return law_results, parliament_results, gemini_results

    async def _generate_tts_text(
        self,
        original_query: str,
        law_results: list,
        parliament_results: list,
        analyzed: AnalyzedQuery
    ) -> GeneratedText:
        """
        TTS用テキストを生成
        
        Args:
            original_query: 元のクエリ
            law_results: 法律検索結果
            parliament_results: 国会議事録検索結果
            analyzed: 解析結果
            
        Returns:
            GeneratedText: 生成されたテキスト
        """
        logger.info("Generating TTS text")
        
        if law_results or parliament_results:
            tts_text = await generate_law_response(
                original_query,
                law_results,
                parliament_results
            )
        else:
            tts_text = GeneratedText(
                text="申し訳ありません。その質問についての情報を見つけることができませんでした。",
                original_query=original_query,
                source="error",
                is_answer=False
            )
        
        logger.info(f"Generated TTS text: {tts_text.text[:100]}...")
        return tts_text

    async def _output_results(
        self,
        script_segment: ScriptSegment,
        tts_text: GeneratedText,
        display_infos: list
    ) -> None:
        """
        結果を出力（TTS & WebSocket配信）
        
        Args:
            script_segment: スクリプトセグメント
            tts_text: TTS用テキスト
            display_infos: 配信情報リスト
        """
        logger.info("Outputting results")
        
        # TTS送信
        tts_result = await send_text_to_tts(
            tts_text.text,
            script_segment.group,
            script_segment.no
        )
        logger.info(f"TTS sent: {tts_result}")
        
        # WebSocket配信（配信画面への情報送信）
        for info in display_infos:
            websocket_message = self._format_websocket_message(info)
            logger.info(f"Broadcasting: {json.dumps(websocket_message, ensure_ascii=False)}")
        
        logger.info("Output completed")

    def _format_websocket_message(self, info: DisplayInfo) -> dict:
        """
        WebSocket送信用メッセージにフォーマット
        
        Args:
            info: 配信情報
            
        Returns:
            WebSocketメッセージ
        """
        return {
            "type": "display_info",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "text": info.text,
                "info_type": info.type,
                "timestamp": info.timestamp,
                "limit": info.limit
            }
        }

    async def process_stream(self) -> None:
        """
        STTストリームを処理（常に待機し続ける）
        
        入力がない場合も常に待機を続け、入力があった時点で処理を開始します。
        """
        logger.info("=" * 60)
        logger.info("STT入力待機中...")
        logger.info("入力を待機しています（Ctrl+Cで終了）")
        logger.info("=" * 60)
        
        try:
            async for script_segment in stt_handler.get_script_stream():
                if script_segment and script_segment.text.strip():
                    try:
                        await self.process_script(script_segment)
                    except Exception as e:
                        logger.error(f"Error processing script: {e}")
        except asyncio.CancelledError:
            logger.info("Stream listener cancelled")
        except Exception as e:
            logger.error(f"Stream processing error: {e}")


async def main():
    """メイン処理"""
    pipeline = SpeechProcessingPipeline()
    
    try:
        # 初期化
        if not await pipeline.initialize():
            logger.error("Failed to initialize pipeline")
            return
        
        logger.info("=" * 60)
        logger.info("GROST システム起動")
        logger.info("STT入力を待機しています...")
        logger.info("=" * 60)
        
        # ストリーム処理
        await pipeline.process_stream()
        
    except KeyboardInterrupt:
        logger.info("=" * 60)
        logger.info("ユーザーにより中断されました")
        logger.info("=" * 60)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        # シャットダウン
        await pipeline.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
