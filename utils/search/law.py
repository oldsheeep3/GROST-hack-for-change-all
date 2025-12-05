"""
法律・国会議事録APIから情報を検索するモジュール

統合API:
- 国会図書館API: https://kokkai.ndl.go.jp/api/
- e-Gov法令検索API: https://laws.e-gov.go.jp/api/2/
"""

import asyncio
import logging
from typing import Optional, List, Any
from dataclasses import dataclass
from datetime import datetime
import aiohttp
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

# API定数
KOKKAI_API_BASE = "https://kokkai.ndl.go.jp/api"
EGOV_API_BASE = "https://laws.e-gov.go.jp/api/2"


@dataclass
class LawDataResult:
    """法律データ検索結果"""
    title: str
    content: str
    law_id: str
    enacted_date: str
    last_updated: str
    article: Optional[str] = None
    source: str = "e-gov"


@dataclass
class ParliamentRecord:
    """国会議事録検索結果（国会図書館API）"""
    title: str
    content: str
    session: int
    date: str
    speaker: str
    speech_id: Optional[str] = None
    meeting_url: Optional[str] = None
    source: str = "kokkai"


class APIClient:
    """API通信クライアント"""

    def __init__(self):
        """初期化"""
        self.session: Optional[aiohttp.ClientSession] = None
        logger.info("APIClient initialized")

    async def initialize(self) -> None:
        """セッション初期化"""
        if self.session is None:
            self.session = aiohttp.ClientSession()
            logger.info("HTTP session created")

    async def shutdown(self) -> None:
        """セッションクローズ"""
        if self.session:
            await self.session.close()
            logger.info("HTTP session closed")

    async def get(self, url: str, params: Optional[dict] = None, timeout: int = 10) -> dict:
        """
        GETリクエスト実行
        
        Args:
            url: リクエストURL
            params: クエリパラメータ
            timeout: タイムアウト（秒）
            
        Returns:
            レスポンスデータ
        """
        await self.initialize()
        
        try:
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    logger.error(f"API request failed: {resp.status}")
                    return {}
        except asyncio.TimeoutError:
            logger.error(f"API request timeout: {url}")
            return {}
        except Exception as e:
            logger.error(f"API request error: {e}")
            return {}


class EGovLawSearcher:
    """e-Gov法令検索APIを使用した検索"""

    def __init__(self, api_client: APIClient):
        """
        初期化
        
        Args:
            api_client: APIクライアント
        """
        self.api_client = api_client
        logger.info("EGovLawSearcher initialized")

    async def search(self, keywords: List[str], limit: int = 3) -> List[LawDataResult]:
        """
        法律データを検索
        
        Args:
            keywords: キーワードリスト
            limit: 取得件数上限
            
        Returns:
            LawDataResult のリスト
        """
        logger.info(f"Searching e-Gov laws with keywords: {keywords}")
        
        results = []
        search_query = " ".join(keywords[:3])
        
        # e-Gov API検索パラメータ
        params = {
            "q": search_query,
            "pageSize": min(limit, 10),
        }
        
        try:
            data = await self.api_client.get(f"{EGOV_API_BASE}/laws", params)
            
            if data and "results" in data:
                for item in data.get("results", [])[:limit]:
                    result = LawDataResult(
                        title=item.get("law_title", f"法律：{search_query}"),
                        content=item.get("law_text", "")[:200],
                        law_id=item.get("law_id", f"EGOV_{len(results)}"),
                        enacted_date=item.get("promulgation_date", ""),
                        last_updated=datetime.now().isoformat(),
                        article=item.get("article_number"),
                        source="e-gov"
                    )
                    results.append(result)
        except Exception as e:
            logger.error(f"e-Gov search error: {e}")
        
        logger.info(f"Found {len(results)} e-Gov law items")
        return results


class KokkaiParliamentSearcher:
    """国会図書館APIを使用した国会議事録検索"""

    def __init__(self, api_client: APIClient):
        """
        初期化
        
        Args:
            api_client: APIクライアント
        """
        self.api_client = api_client
        logger.info("KokkaiParliamentSearcher initialized")

    async def search_speech(self, keywords: List[str], limit: int = 3) -> List[ParliamentRecord]:
        """
        発言を検索（発言単位出力）- 最新の議事録のみ参照
        
        Args:
            keywords: キーワードリスト
            limit: 取得件数上限
            
        Returns:
            ParliamentRecord のリスト
        """
        logger.info(f"Searching Kokkai speeches with keywords: {keywords}")
        
        results = []
        search_query = " ".join(keywords[:3])
        
        # 国会図書館API検索パラメータ
        # 最新の議事録を優先的に参照するため、降順でソート（デフォルト）
        params = {
            "any": search_query,
            "maximumRecords": min(limit, 100),
            "recordPacking": "json",
        }
        
        try:
            data = await self.api_client.get(f"{KOKKAI_API_BASE}/speech", params)
            
            if data and "speechRecord" in data:
                for item in data.get("speechRecord", [])[:limit]:
                    result = ParliamentRecord(
                        title=item.get("nameOfMeeting", "国会議事録"),
                        content=item.get("speech", "")[:200],
                        session=item.get("session", 0),
                        date=item.get("date", ""),
                        speaker=item.get("speaker", ""),
                        speech_id=item.get("speechID"),
                        meeting_url=item.get("meetingURL"),
                        source="kokkai"
                    )
                    results.append(result)
        except Exception as e:
            logger.error(f"Kokkai search error: {e}")
        
        logger.info(f"Found {len(results)} Kokkai speeches (latest first)")
        return results

    async def search_meeting(self, keywords: List[str], limit: int = 3) -> List[ParliamentRecord]:
        """
        会議を検索（会議単位簡易出力）- 最新の議事録のみ参照
        
        Args:
            keywords: キーワードリスト
            limit: 取得件数上限
            
        Returns:
            ParliamentRecord のリスト
        """
        logger.info(f"Searching Kokkai meetings with keywords: {keywords}")
        
        results = []
        search_query = " ".join(keywords[:3])
        
        # 最新の議事録を優先的に参照するため、日付フィルタを使用
        # 過去10年分（2014年以降）に限定
        from datetime import datetime, timedelta
        ten_years_ago = (datetime.now() - timedelta(days=365*10)).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")
        
        params = {
            "any": search_query,
            "from": ten_years_ago,  # 過去10年に限定
            "until": today,
            "maximumRecords": min(limit, 100),
            "recordPacking": "json",
        }
        
        try:
            data = await self.api_client.get(f"{KOKKAI_API_BASE}/meeting_list", params)
            
            if data and "meetingRecord" in data:
                for item in data.get("meetingRecord", [])[:limit]:
                    result = ParliamentRecord(
                        title=item.get("nameOfMeeting", "国会会議"),
                        content=f"第{item.get('session', '')}回 {item.get('nameOfHouse', '')}",
                        session=item.get("session", 0),
                        date=item.get("date", ""),
                        speaker=item.get("nameOfHouse", ""),
                        meeting_url=item.get("meetingURL"),
                        source="kokkai"
                    )
                    results.append(result)
        except Exception as e:
            logger.error(f"Kokkai meeting search error: {e}")
        
        logger.info(f"Found {len(results)} Kokkai meetings (past 10 years, latest first)")
        return results


class LawDatabaseHandler:
    """法律・国会議事録API統合ハンドラー
    
    最新の議事録を優先的に参照するように設計：
    - 国会図書館APIの検索結果は日付降順（最新が先）
    - 過去10年分に限定して検索（大昔の議事録は除外）
    """

    def __init__(self):
        """初期化"""
        self.api_client = APIClient()
        self.egov_searcher = EGovLawSearcher(self.api_client)
        self.kokkai_searcher = KokkaiParliamentSearcher(self.api_client)
        self.is_connected = False
        logger.info("LawDatabaseHandler initialized with real APIs")

    async def connect(self) -> bool:
        """
        APIに接続初期化
        
        Returns:
            接続成功フラグ
        """
        logger.info("Initializing API connections")
        await self.api_client.initialize()
        self.is_connected = True
        logger.info("API connections initialized")
        return True

    async def search_law(self, keywords: List[str], limit: int = 3) -> List[LawDataResult]:
        """
        e-Gov法令から検索
        
        Args:
            keywords: キーワードリスト
            limit: 取得件数上限
            
        Returns:
            LawDataResult のリスト
        """
        if not self.is_connected:
            await self.connect()
        
        return await self.egov_searcher.search(keywords, limit)

    async def search_parliament(self, keywords: List[str], limit: int = 3) -> List[ParliamentRecord]:
        """
        国会議事録から検索
        
        Args:
            keywords: キーワードリスト
            limit: 取得件数上限
            
        Returns:
            ParliamentRecord のリスト
        """
        if not self.is_connected:
            await self.connect()
        
        return await self.kokkai_searcher.search_speech(keywords, limit)

    async def search_all(self, keywords: List[str], limit: int = 3) -> tuple[List[LawDataResult], List[ParliamentRecord]]:
        """
        法律データと国会議事録の両方を検索（並行実行）
        
        Args:
            keywords: キーワードリスト
            limit: 取得件数上限
            
        Returns:
            (LawDataResult, ParliamentRecord) のタプル
        """
        if not self.is_connected:
            await self.connect()
        
        law_results, parliament_results = await asyncio.gather(
            self.search_law(keywords, limit),
            self.search_parliament(keywords, limit)
        )
        
        return law_results, parliament_results

    async def disconnect(self) -> None:
        """API接続を切断"""
        logger.info("Disconnecting from APIs")
        await self.api_client.shutdown()
        self.is_connected = False


# グローバルインスタンス
law_handler = LawDatabaseHandler()


async def search_law_data(keywords: List[str], limit: int = 3) -> List[LawDataResult]:
    """
    法律データを検索（e-Gov）
    
    Args:
        keywords: キーワードリスト
        limit: 取得件数上限
        
    Returns:
        LawDataResult のリスト
    """
    if not law_handler.is_connected:
        await law_handler.connect()
    
    return await law_handler.search_law(keywords, limit)


async def search_parliament_records(keywords: List[str], limit: int = 3) -> List[ParliamentRecord]:
    """
    国会議事録を検索（国会図書館）
    
    Args:
        keywords: キーワードリスト
        limit: 取得件数上限
        
    Returns:
        ParliamentRecord のリスト
    """
    if not law_handler.is_connected:
        await law_handler.connect()
    
    return await law_handler.search_parliament(keywords, limit)


async def initialize_law_db() -> bool:
    """
    法律DBAPIを初期化
    
    Returns:
        初期化成功フラグ
    """
    global law_handler
    law_handler = LawDatabaseHandler()
    return await law_handler.connect()


async def shutdown_law_db() -> None:
    """法律DBAPIをシャットダウン"""
    await law_handler.disconnect()
