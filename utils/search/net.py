"""
Gemini APIを使用した情報検索モジュール
レート制限対応版（リトライ・キューイング機能付き）
"""

import asyncio
import logging
from typing import Optional, List
from dataclasses import dataclass
import google.generativeai as genai

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """検索結果"""
    query: str
    results: List[str]
    source: str = "gemini"
    confidence: float = 1.0


class GeminiSearchEngine:
    """Gemini APIを使用した検索エンジン（レート制限対応）"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初期化
        
        Args:
            api_key: Gemini APIキー
        """
        self.api_key = api_key
        self.is_initialized = False
        self.model = None
        
        # リトライ・キューイング設定
        self.max_retries = 3
        self.retry_delay_base = 2  # 秒
        self.concurrent_requests = asyncio.Semaphore(1)  # 同時実行数を1に制限（レート制限対策）
        
        logger.info("GeminiSearchEngine initialized")

    async def initialize(self) -> bool:
        """
        エンジンを初期化
        
        Returns:
            初期化成功フラグ
        """
        logger.info("Initializing Gemini API connection")
        try:
            # APIキー設定
            import os
            api_key = self.api_key or os.getenv("GEMINI_API_KEY")
            
            if not api_key:
                logger.warning("Gemini API key not found. Running in mock mode.")
                self.is_initialized = True  # モードで動作継続
                return True
            
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel("gemini-2.0-flash-lite")
            self.is_initialized = True
            logger.info("Gemini API initialized successfully")
            return True
        except Exception as e:
            logger.warning(f"Failed to initialize Gemini API: {e}. Running in mock mode.")
            self.is_initialized = True  # エラー時もモードで継続
            return True

    async def search(self, query: str, keywords: List[str]) -> SearchResult:
        """
        Gemini APIで情報を検索（リトライ対応）
        
        Args:
            query: 検索クエリ
            keywords: キーワードリスト
            
        Returns:
            SearchResult: 検索結果
        """
        if not self.is_initialized:
            logger.error("Engine not initialized")
            return SearchResult(query=query, results=[])

        # セマフォを使用して同時実行数を制限
        async with self.concurrent_requests:
            return await self._search_with_retry(query, keywords)

    async def _search_with_retry(self, query: str, keywords: List[str]) -> SearchResult:
        """
        リトライロジック付きの検索実行
        
        Args:
            query: 検索クエリ
            keywords: キーワードリスト
            
        Returns:
            SearchResult: 検索結果
        """
        logger.info(f"Searching with Gemini: {query[:60]}...")
        
        # Gemini API が設定されていない場合はモック応答
        if self.model is None:
            logger.debug("Mock mode: returning mock response")
            results = ["Mock response: " + query[:100]]
            return SearchResult(
                query=query,
                results=results,
                source="gemini_mock",
                confidence=0.5
            )
        
        # リトライループ
        for attempt in range(self.max_retries):
            try:
                # 実際のGemini API呼び出し
                response = self.model.generate_content(query)
                results = [response.text]
                source = "gemini"
                
                logger.info(f"Search completed successfully (attempt {attempt + 1})")
                return SearchResult(
                    query=query,
                    results=results,
                    source=source,
                    confidence=0.85
                )
                
            except Exception as e:
                error_msg = str(e)
                is_rate_limit = "429" in error_msg or "Resource exhausted" in error_msg
                
                logger.warning(f"API error (attempt {attempt + 1}/{self.max_retries}): {error_msg[:100]}")
                
                # レート制限エラー（429）の場合
                if is_rate_limit:
                    if attempt < self.max_retries - 1:
                        # 指数バックオフでリトライ
                        wait_time = self.retry_delay_base ** attempt
                        logger.info(f"Rate limited. Waiting {wait_time}s before retry...")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        logger.error("Max retries exceeded due to rate limit")
                        # リトライ回数超過：モック応答にフォールバック
                        return SearchResult(
                            query=query,
                            results=["Mock response due to rate limit"],
                            source="gemini_mock",
                            confidence=0.3
                        )
                else:
                    # その他のエラー：即座にモック応答
                    logger.warning(f"Gemini API error, using mock response: {error_msg[:80]}")
                    return SearchResult(
                        query=query,
                        results=["Mock response due to API error"],
                        source="gemini_mock",
                        confidence=0.3
                    )
        
        # リトライ回数超過のフォールバック
        return SearchResult(
            query=query,
            results=["Mock response due to max retries"],
            source="gemini_mock",
            confidence=0.3
        )

    async def search_batch(self, queries: List[tuple[str, List[str]]]) -> List[SearchResult]:
        """
        複数クエリを一括検索（キューイング対応）
        
        Args:
            queries: (query, keywords) のタプルのリスト
            
        Returns:
            SearchResult のリスト
        """
        # セマフォのため、タスクは順序よく実行される
        tasks = [self.search(query, keywords) for query, keywords in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 例外をフィルタリング
        return [r for r in results if isinstance(r, SearchResult)]

    async def shutdown(self) -> None:
        """エンジンをシャットダウン"""
        logger.info("Shutting down Gemini API connection")
        self.is_initialized = False


# グローバルインスタンス
gemini_engine = GeminiSearchEngine()


async def search_with_gemini(query: str, keywords: List[str]) -> SearchResult:
    """
    Gemini APIで情報を検索
    
    Args:
        query: 検索クエリ
        keywords: キーワードリスト
        
    Returns:
        SearchResult: 検索結果
    """
    if not gemini_engine.is_initialized:
        await gemini_engine.initialize()
    
    return await gemini_engine.search(query, keywords)


async def initialize_gemini(api_key: Optional[str] = None) -> bool:
    """
    Gemini APIを初期化
    
    Args:
        api_key: APIキー
        
    Returns:
        初期化成功フラグ
    """
    global gemini_engine
    gemini_engine = GeminiSearchEngine(api_key)
    return await gemini_engine.initialize()


async def shutdown_gemini() -> None:
    """Gemini APIをシャットダウン"""
    await gemini_engine.shutdown()