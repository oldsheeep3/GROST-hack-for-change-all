"""
検索した情報をもとに配信画面に乗せるTipsや法令の要約を生成するモジュール
"""

import asyncio
import logging
from typing import Optional, List, Literal
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


@dataclass
class DisplayInfo:
    """配信画面用情報"""
    text: str
    type: Literal["TIPS", "LAWDATA"]
    timestamp: str
    limit: str


class InfoGenerator:
    """配信画面用情報生成エンジン"""

    def __init__(self):
        """初期化"""
        self.display_duration_hours = 24  # 情報表示時間（時間）
        logger.info("InfoGenerator initialized")

    async def generate_tips(self, content: str) -> DisplayInfo:
        """
        TIPSを生成
        
        Args:
            content: TIP内容
            
        Returns:
            DisplayInfo: 配信画面用情報
        """
        logger.info(f"Generating TIPS: {content[:50]}...")
        await asyncio.sleep(0.1)
        
        now = datetime.now()
        limit = now + timedelta(hours=self.display_duration_hours)
        
        info = DisplayInfo(
            text=content,
            type="TIPS",
            timestamp=now.isoformat(),
            limit=limit.isoformat()
        )
        
        logger.info(f"Generated TIPS: {asdict(info)}")
        return info

    async def generate_law_data_info(
        self,
        law_title: str,
        law_content: str,
        law_id: Optional[str] = None,
        article: Optional[str] = None
    ) -> DisplayInfo:
        """
        法令データから配信画面用情報を生成
        
        Args:
            law_title: 法律タイトル
            law_content: 法律内容
            law_id: 法律ID
            article: 条文
            
        Returns:
            DisplayInfo: 配信画面用情報
        """
        logger.info(f"Generating law data info: {law_title}")
        await asyncio.sleep(0.15)
        
        # 要約を生成
        summary = await self._summarize_law(law_title, law_content, article)
        
        now = datetime.now()
        limit = now + timedelta(hours=self.display_duration_hours)
        
        info = DisplayInfo(
            text=summary,
            type="LAWDATA",
            timestamp=now.isoformat(),
            limit=limit.isoformat()
        )
        
        logger.info(f"Generated law data info: {asdict(info)}")
        return info

    async def generate_batch_infos(
        self,
        law_results: List,
        parliament_results: Optional[List] = None
    ) -> List[DisplayInfo]:
        """
        複数の検索結果から一括で配信画面用情報を生成
        
        Args:
            law_results: 法律検索結果のリスト
            parliament_results: 国会議事録検索結果のリスト（オプション）
            
        Returns:
            DisplayInfo のリスト
        """
        logger.info(f"Generating batch infos from {len(law_results)} law results")
        
        infos = []
        
        # 法律データから生成
        for law_result in law_results[:3]:  # 最大3件
            info = await self.generate_law_data_info(
                law_result.title,
                law_result.content,
                law_result.law_id,
                law_result.article
            )
            infos.append(info)
        
        # 国会議事録から生成（TIPSとして）
        if parliament_results:
            for parliament_result in parliament_results[:2]:  # 最大2件
                tips_content = f"国会議事録: {parliament_result.speaker}の発言 - {parliament_result.title}"
                tips = await self.generate_tips(tips_content)
                infos.append(tips)
        
        logger.info(f"Generated {len(infos)} display infos")
        return infos

    async def _summarize_law(
        self,
        law_title: str,
        law_content: str,
        article: Optional[str] = None
    ) -> str:
        """
        法律を要約
        
        Args:
            law_title: 法律タイトル
            law_content: 法律内容
            article: 条文
            
        Returns:
            要約テキスト
        """
        # 要約を生成（モック実装）
        summary_parts = [law_title]
        
        if article:
            summary_parts.append(f"({article})")
        
        # 内容を最初の100文字に制限
        content_summary = law_content[:100]
        summary_parts.append(f": {content_summary}...")
        
        return "".join(summary_parts)

    def format_as_json(self, info: DisplayInfo) -> str:
        """
        DisplayInfoをJSON形式にフォーマット
        
        Args:
            info: DisplayInfo
            
        Returns:
            JSON文字列
        """
        return json.dumps(asdict(info), ensure_ascii=False, indent=2)

    def format_as_websocket_message(self, info: DisplayInfo) -> dict:
        """
        WebSocket送信用のメッセージ形式に変換
        
        Args:
            info: DisplayInfo
            
        Returns:
            WebSocket送信用辞書
        """
        return {
            "type": "display_info",
            "data": asdict(info)
        }


# グローバルインスタンス
info_generator = InfoGenerator()


async def generate_tips_info(content: str) -> DisplayInfo:
    """
    TIPSを生成
    
    Args:
        content: TIP内容
        
    Returns:
        DisplayInfo: 配信画面用情報
    """
    return await info_generator.generate_tips(content)


async def generate_law_info(
    law_title: str,
    law_content: str,
    law_id: Optional[str] = None,
    article: Optional[str] = None
) -> DisplayInfo:
    """
    法令情報を生成
    
    Args:
        law_title: 法律タイトル
        law_content: 法律内容
        law_id: 法律ID
        article: 条文
        
    Returns:
        DisplayInfo: 配信画面用情報
    """
    return await info_generator.generate_law_data_info(law_title, law_content, law_id, article)


async def generate_display_infos(
    law_results: List,
    parliament_results: Optional[List] = None
) -> List[DisplayInfo]:
    """
    複数の検索結果から配信画面用情報を生成
    
    Args:
        law_results: 法律検索結果のリスト
        parliament_results: 国会議事録検索結果のリスト
        
    Returns:
        DisplayInfo のリスト
    """
    return await info_generator.generate_batch_infos(law_results, parliament_results)
