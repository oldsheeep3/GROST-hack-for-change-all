"""
デバッグモードでシステムを起動

main.pyとdebug_client.pyを同時に起動し、
ブラウザから手動でSTT入力をテストできます
"""

import asyncio
import logging
import os

# 環境変数設定
try:
    from env import gemini as gemini_api_key
    if gemini_api_key:
        os.environ["GEMINI_API_KEY"] = gemini_api_key
        logging.getLogger(__name__).debug("GEMINI_API_KEY loaded from env.py")
except ImportError:
    pass

from main import SpeechProcessingPipeline
from debug_client import DebugSTTClient
from utils.getScript import stt_handler

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """メイン処理"""
    
    # STTハンドラーにキューを設定（共有）
    stt_handler.input_queue = asyncio.Queue()
    logger.info("STT input queue initialized")
    
    # パイプライン初期化
    pipeline = SpeechProcessingPipeline()
    if not await pipeline.initialize():
        logger.error("Failed to initialize pipeline")
        return
    
    # デバッグクライアント起動
    debug_client = DebugSTTClient(host='0.0.0.0', port=8888)
    await debug_client.start()
    
    # 両方を並行実行
    try:
        await asyncio.gather(
            pipeline.process_stream(),  # STT入力処理
            keep_alive()  # サーバー維持
        )
    except KeyboardInterrupt:
        logger.info("\n\n終了シグナル受信")
    finally:
        await pipeline.shutdown()
        logger.info("システム終了")


async def keep_alive():
    """サーバーを維持"""
    while True:
        await asyncio.sleep(3600)


if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║        🚀 GROST システム デバッグモード起動 🚀           ║
║                                                          ║
║  📍 デバッグクライアント: http://localhost:8888         ║
║  💡 ブラウザでアクセスして入力をテストできます          ║
║  🛑 終了: Ctrl+C                                        ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 終了しました")
