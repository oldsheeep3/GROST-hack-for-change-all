"""
Gemini API問い合わせ専用コンポーネント
プロンプトを一元管理し、調整しやすい設計
"""

import logging
from utils.search.net import search_with_gemini

logger = logging.getLogger(__name__)


class GeminiCommentaryGenerator:
    """Gemini APIによる補足・コメント生成コンポーネント"""

    # プロンプトテンプレート（調整しやすいように一元管理）
    # 第三者視点：発言の政治的背景や文脈を客観的に解説
    SUPPLEMENT_PROMPT_TEMPLATE = (
        "次の国会発言について、第三者として政治的背景や文脈を客観的に解説してください。1文で簡潔に。\n"
        "発言: {sentence}"
    )
    
    # 第三者視点：発言の政治的意味や影響を分析的にコメント
    COMMENTARY_PROMPT_TEMPLATE = (
        "次の国会発言について、第三者として政治的な意味・影響・重要性を分析的にコメントしてください。1文で簡潔に。\n"
        "発言: {sentence}"
    )

    @staticmethod
    async def generate_supplement(sentence: str) -> str:
        """Gemini APIで補足説明を生成"""
        prompt = GeminiCommentaryGenerator.SUPPLEMENT_PROMPT_TEMPLATE.format(sentence=sentence)
        try:
            # keywordsを抽出（簡易版）
            from utils.gen.sentence_history import SentenceHistory
            keywords = SentenceHistory._extract_keywords(sentence)
            result = await search_with_gemini(prompt, keywords)
            return result.results[0] if result.results else "補足情報取得に失敗しました。"
        except Exception as e:
            logger.error(f"Gemini補足生成エラー: {e}")
            return "補足情報取得に失敗しました。"

    @staticmethod
    async def generate_commentary(sentence: str) -> str:
        """Gemini APIでコメントを生成"""
        prompt = GeminiCommentaryGenerator.COMMENTARY_PROMPT_TEMPLATE.format(sentence=sentence)
        try:
            # keywordsを抽出（簡易版）
            from utils.gen.sentence_history import SentenceHistory
            keywords = SentenceHistory._extract_keywords(sentence)
            result = await search_with_gemini(prompt, keywords)
            return result.results[0] if result.results else "コメント取得に失敗しました。"
        except Exception as e:
            logger.error(f"Geminiコメント生成エラー: {e}")
            return "コメント取得に失敗しました。"

    @staticmethod
    async def generate(sentence: str) -> tuple[str, str]:
        """
        補足説明とコメントを並行生成
        Returns: (supplement, commentary)
        """
        import asyncio
        supplement, commentary = await asyncio.gather(
            GeminiCommentaryGenerator.generate_supplement(sentence),
            GeminiCommentaryGenerator.generate_commentary(sentence)
        )
        return supplement, commentary


class GeminiContentGenerator:
    """Gemini APIによる発言内容思考生成コンポーネント"""

    # 発言内容を第三者視点で分析・背景を考えるプロンプト
    CONTENT_THINKING_PROMPT_TEMPLATE = (
        "次の国会発言を、第三者として分析してください。この発言の主なメッセージ・政治的狙い・背景にある課題を簡潔に3文以内で抽出してください。\n"
        "発言: {sentence}"
    )

    # 分析内容を、第三者の客観的で親しみやすい解説に変換するプロンプト
    COLLOQUIAL_CONVERSION_PROMPT_TEMPLATE = (
        "次の分析内容を、第三者としての客観的で中立的な解説に変換してください。一般視聴者にもわかりやすく、親しみやすく解説してください。\n"
        "分析内容: {content}"
    )

    @staticmethod
    async def generate_content_thinking(sentence: str) -> str:
        """
        発言の主なメッセージを分析・抽出
        """
        prompt = GeminiContentGenerator.CONTENT_THINKING_PROMPT_TEMPLATE.format(sentence=sentence)
        try:
            # keywordsを抽出
            from utils.gen.sentence_history import SentenceHistory
            keywords = SentenceHistory._extract_keywords(sentence)
            result = await search_with_gemini(prompt, keywords)
            return result.results[0] if result.results else "内容抽出に失敗しました。"
        except Exception as e:
            logger.error(f"Gemini内容思考生成エラー: {e}")
            return "内容抽出に失敗しました。"

    @staticmethod
    async def generate_colloquial(content: str) -> str:
        """
        分析内容を解説化
        """
        prompt = GeminiContentGenerator.COLLOQUIAL_CONVERSION_PROMPT_TEMPLATE.format(content=content)
        try:
            # contentからキーワード抽出
            from utils.gen.sentence_history import SentenceHistory
            keywords = SentenceHistory._extract_keywords(content)
            result = await search_with_gemini(prompt, keywords)
            return result.results[0] if result.results else "口語化に失敗しました。"
        except Exception as e:
            logger.error(f"Gemini口語化エラー: {e}")
            return "口語化に失敗しました。"

    @staticmethod
    async def generate_full(sentence: str) -> str:
        """
        2ステップ生成：思考 → 口語化
        Returns: 最終的なスポーツ実況風テキスト
        """
        # ステップ1：思考
        thinking = await GeminiContentGenerator.generate_content_thinking(sentence)
        logger.info(f"思考: {thinking[:50]}...")
        
        # ステップ2：口語化
        colloquial = await GeminiContentGenerator.generate_colloquial(thinking)
        logger.info(f"口語化: {colloquial[:50]}...")
        
        return colloquial
