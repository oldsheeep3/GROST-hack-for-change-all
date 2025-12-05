"""
STT -> テキスト解析 -> 情報検索 -> テキスト生成 -> TTS & 配信画面
統合処理パイプライン
"""

import asyncio
import logging
from typing import Optional
import json

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ユーティリティのインポート
from utils.getScript import get_script_stream, stt_handler
from utils.sendScript import initialize_tts, send_text_to_tts, shutdown_tts, tts_handler
from utils.search.index import analyze_script
from utils.search.net import initialize_gemini, search_with_gemini, shutdown_gemini
from utils.search.law import initialize_law_db, search_law_data, search_parliament_records, shutdown_law_db
from utils.gen.text import generate_law_response, generate_tts_text
from utils.gen.info import generate_display_infos


class SpeechProcessingPipeline:
    """STT -> 処理 -> TTS/表示 パイプライン"""

    def __init__(self):
        """初期化"""
        self.is_initialized = False
        logger.info("SpeechProcessingPipeline initialized")

    async def initialize(self) -> bool:
        """
        パイプラインを初期化
        
        Returns:
            初期化成功フラグ
        """
        logger.info("Initializing speech processing pipeline...")
        
        try:
            # 各コンポーネントを初期化
            await initialize_tts()
            await initialize_gemini()
            await initialize_law_db()
            
            self.is_initialized = True
            logger.info("Pipeline initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize pipeline: {e}")
            return False

    async def shutdown(self) -> None:
        """パイプラインをシャットダウン"""
        logger.info("Shutting down speech processing pipeline...")
        await shutdown_tts()
        await shutdown_gemini()
        await shutdown_law_db()
        logger.info("Pipeline shut down")

    async def process_speech(self) -> None:
        """
        STTストリームを処理
        フロー: STT -> 解析 -> 検索 -> テキスト生成 -> TTS & 配信
        """
        if not self.is_initialized:
            logger.error("Pipeline not initialized")
            return

        logger.info("Starting speech processing loop")
        
        try:
            async for script_segment in get_script_stream():
                logger.info(f"Processing: {script_segment.text}")
                
                # 1. テキストを解析
                analyzed = analyze_script(script_segment.text)
                
                # 2. 情報を検索
                logger.info(f"Searching with keywords: {analyzed.keywords}")
                
                # Geminiと法律DBを並行検索
                gemini_result = await search_with_gemini(
                    script_segment.text,
                    analyzed.keywords
                )
                law_results, parliament_results = await asyncio.gather(
                    search_law_data(analyzed.keywords),
                    search_parliament_records(analyzed.keywords)
                )
                
                # 3. TTS用テキストを生成
                logger.info("Generating TTS text...")
                if law_results or parliament_results:
                    tts_text = await generate_law_response(
                        script_segment.text,
                        law_results,
                        parliament_results
                    )
                else:
                    tts_text = await generate_tts_text(
                        script_segment.text,
                        gemini_result.results,
                        "general"
                    )
                
                # 4. TTSに送信
                await send_text_to_tts(
                    tts_text.text,
                    script_segment.group,
                    script_segment.no
                )
                
                # 5. 配信画面用情報を生成
                if law_results or parliament_results:
                    display_infos = await generate_display_infos(
                        law_results,
                        parliament_results
                    )
                    
                    # WebSocket経由で配信画面に送信
                    for info in display_infos:
                        logger.info(f"Sending to broadcast: {json.dumps({'type': info.type, 'text': info.text[:50]}, ensure_ascii=False)}")
                
                # センテンス終了時の処理
                stt_handler.on_sentence_end()
                
        except Exception as e:
            logger.error(f"Error in speech processing: {e}")
            raise

    async def main(self) -> None:
        """メイン処理"""
        logger.info("Speech Processing Pipeline started")
        
        try:
            if not await self.initialize():
                logger.error("Failed to initialize pipeline")
                return
            
            await self.process_speech()
            
        finally:
            await self.shutdown()
            logger.info("Speech Processing Pipeline stopped")


async def main():
    """アプリケーションエントリーポイント"""
    pipeline = SpeechProcessingPipeline()
    await pipeline.main()


if __name__ == "__main__":
    asyncio.run(main())
