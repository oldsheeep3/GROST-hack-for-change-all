"""
TTSに文字列を送信するモジュール
"""

import asyncio
import logging
import json
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


@dataclass
class TextMessage:
    """TTS送信用テキストメッセージ"""
    text: str
    timestamp: str
    group: int
    no: int


class TextToSpeechHandler:
    """TTS処理ハンドラー"""

    def __init__(self):
        """初期化"""
        self.message_queue = []
        self.is_connected = False
        logger.info("TextToSpeechHandler initialized")

    async def connect(self, websocket_url: Optional[str] = None) -> bool:
        """
        WebSocket接続を確立
        
        Args:
            websocket_url: WebSocketサーバーのURL（モック用）
            
        Returns:
            接続成功フラグ
        """
        logger.info(f"Connecting to TTS service: {websocket_url or 'mock'}")
        # モック実装：実際のWebSocket接続に置き換える
        await asyncio.sleep(0.1)
        self.is_connected = True
        logger.info("Connected to TTS service")
        return True

    async def send_text(self, text: str, group: int, no: int) -> bool:
        """
        TTSに文字列を送信
        
        Args:
            text: 送信するテキスト
            group: グループID
            no: 番号
            
        Returns:
            送信成功フラグ
        """
        if not self.is_connected:
            logger.error("Not connected to TTS service")
            return False

        message = TextMessage(
            text=text,
            timestamp=datetime.now().isoformat(),
            group=group,
            no=no
        )

        # JSON形式で送信
        message_dict = asdict(message)
        logger.info(f"Sending to TTS: {json.dumps(message_dict, ensure_ascii=False)}")
        
        # モック実装：実際のWebSocket送信に置き換える
        await asyncio.sleep(0.1)
        print("==========")
        print(message)
        print("==========")
        self.message_queue.append(message)
        
        return True

    async def send_batch(self, messages: list[tuple[str, int, int]]) -> list[bool]:
        """
        複数メッセージを一括送信
        
        Args:
            messages: (text, group, no) のタプルのリスト
            
        Returns:
            各メッセージの送信結果
        """
        results = []
        for text, group, no in messages:
            result = await self.send_text(text, group, no)
            results.append(result)
        return results

    async def disconnect(self) -> None:
        """接続を切断"""
        logger.info("Disconnecting from TTS service")
        self.is_connected = False
        logger.info("Disconnected from TTS service")

    def get_queue(self) -> list[TextMessage]:
        """キューに溜まったメッセージを取得"""
        return self.message_queue.copy()

    def clear_queue(self) -> None:
        """キューをクリア"""
        self.message_queue.clear()


# グローバルインスタンス
tts_handler = TextToSpeechHandler()


async def send_text_to_tts(text: str, group: int, no: int) -> bool:
    """
    TTSに文字列を送信
    
    Args:
        text: 送信するテキスト
        group: グループID
        no: 番号
        
    Returns:
        送信成功フラグ
    """
    return await tts_handler.send_text(text, group, no)


async def initialize_tts(websocket_url: Optional[str] = None) -> bool:
    """
    TTS接続を初期化
    
    Args:
        websocket_url: WebSocketサーバーのURL
        
    Returns:
        初期化成功フラグ
    """
    return await tts_handler.connect(websocket_url)


async def shutdown_tts() -> None:
    """TTS接続をシャットダウン"""
    await tts_handler.disconnect()
