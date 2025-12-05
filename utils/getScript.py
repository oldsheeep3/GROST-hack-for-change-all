"""
STTから文字列を取得するモジュール
"""

import asyncio
import logging
from datetime import datetime
from typing import AsyncIterator
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ScriptSegment:
    """STTから取得した文字列情報"""
    text: str
    timestamp: str
    group: int
    no: int


class SpeechToTextHandler:
    """STT処理ハンドラー"""

    def __init__(self):
        """初期化"""
        self.segment_counter = 0
        self.group_counter = 0
        self.input_queue = None  # デバッグモードで外部から設定される
        logger.info("SpeechToTextHandler initialized")

    async def get_script_stream(self) -> AsyncIterator[ScriptSegment]:
        """
        STTから文字列をストリーム取得（常に待機し続ける）
        
        入力がない場合も常に待機を続け、入力があった時点で処理を開始します。
        
        Yields:
            ScriptSegment: センテンスごとの情報
        """
        logger.info("STT stream listener started - waiting for input indefinitely")
        
        self.segment_counter = 0
        
        # 入力キューを作成（デバッグモードでは外部から設定される）
        if self.input_queue is None:
            self.input_queue = asyncio.Queue()
            logger.info("Input queue created (internal)")
        else:
            logger.info("Input queue already set (external)")
        
        # 常に待機し続ける（終了しない）
        while True:
            try:
                # 入力を待つ（1秒ごとにタイムアウトして待機状態を確認）
                try:
                    input_text = await asyncio.wait_for(self.input_queue.get(), timeout=1.0)
                    
                    # 入力があった場合、セグメントを生成して yield
                    segment = await self.receive_input(input_text)
                    yield segment
                    
                except asyncio.TimeoutError:
                    # タイムアウト時は待機を継続
                    logger.debug("Waiting for STT input...")
                    continue
                
                # TODO: 実際のSTT実装に置き換える
                # self.input_queue.put_nowait() で外部から入力を受け取る
                
            except asyncio.CancelledError:
                logger.info("STT stream listener cancelled")
                break
            except Exception as e:
                logger.error(f"STT stream error: {e}")
                await asyncio.sleep(1)  # エラー時も待機を続ける

    async def receive_input(self, text: str) -> ScriptSegment:
        """
        外部から入力を受け取る
        
        Args:
            text: 入力テキスト
            
        Returns:
            ScriptSegment: 生成されたセグメント
        """
        self.segment_counter += 1
        
        segment = ScriptSegment(
            text=text,
            timestamp=datetime.now().isoformat(),
            group=self.group_counter,
            no=self.segment_counter
        )
        
        logger.info(f"Received input: {segment.text}")
        return segment

    async def process_script(self, callback) -> None:
        """
        STTストリームを処理（常に待機）
        
        Args:
            callback: 文字列を受け取るコールバック関数
        """
        async for script_segment in self.get_script_stream():
            if script_segment:
                await callback(script_segment)

    def on_sentence_end(self) -> None:
        """センテンス終了時の処理"""
        self.group_counter += 1
        logger.info(f"Sentence group {self.group_counter} finished")

    def reset(self) -> None:
        """カウンターをリセット"""
        self.segment_counter = 0
        self.group_counter = 0
        logger.info("SpeechToTextHandler reset")


# グローバルインスタンス
stt_handler = SpeechToTextHandler()


async def get_script_stream() -> AsyncIterator[ScriptSegment]:
    """
    STTからスクリプトをストリーム取得（常に待機し続ける）
    
    Returns:
        AsyncIterator[ScriptSegment]: スクリプトセグメントのストリーム
    """
    async for segment in stt_handler.get_script_stream():
        yield segment

        """カウンターをリセット"""
        self.segment_counter = 0
        self.group_counter = 0
        logger.info("SpeechToTextHandler reset")


# グローバルインスタンス
stt_handler = SpeechToTextHandler()


async def get_script_stream() -> AsyncIterator[ScriptSegment]:
    """
    STTからスクリプトをストリーム取得
    
    Returns:
        AsyncIterator[ScriptSegment]: スクリプトセグメントのストリーム
    """
    async for segment in stt_handler.get_script_stream():
        yield segment
