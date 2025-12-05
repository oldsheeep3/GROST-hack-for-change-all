"""
検索した情報をもとにTTSでしゃべらせる文章を生成するモジュール
国会の発言をセンテンスごとにリアルタイムで第三者視点から解説

最適化版（API呼び出し削減）：
1回の統合API呼び出しで：分析＋口語訳＋INFO出力を同時取得
"""

import asyncio
import logging
from typing import Optional, List

from utils.gen.models import GeneratedText
from utils.gen.sentence_history import SentenceHistory
from utils.gen.text_converter import TextConverter
from utils.gen.sports_formatter import SportsCommentaryFormatter
from utils.gen.gemini_analyzer import GeminiAnalyzer

logger = logging.getLogger(__name__)


class TextGenerator:
    """TTS用テキスト生成エンジン（第三者視点での政治解説モード対応）"""

    def __init__(self):
        self.history = SentenceHistory(expiry_seconds=300)
        self.templates = {
            "law": "法律の内容についてです。{content}",
            "parliament": "国会での議論内容です。{content}",
            "general": "{content}",
        }
        logger.info("TextGenerator initialized (第三者視点解説モード＆2ステップ分析)")

    async def generate_from_parliament_sentence(
        self,
        sentence: str,
        speaker: Optional[str] = None
    ) -> Optional[GeneratedText]:
        """
        国会発言のセンテンスから第三者視点での解説テキストを生成
        最適化版：1回のAPI呼び出しで分析＋口語訳＋INFO出力を取得
        
        Args:
            sentence: 発言センテンス
            speaker: 発言者名
            
        Returns:
            GeneratedText: 生成されたテキスト（重複の場合はNone）
        """
        logger.info(f"解説モード開始（最適化版）: {sentence[:50]}...")

        # フィルタリング
        if len(sentence) < 10 or TextConverter.is_meaningless(sentence):
            logger.debug("スキップ: 短すぎる・意味がない")
            return None
        
        if self.history.is_similar(sentence):
            logger.debug("スキップ: 重複内容")
            return None
        
        # 統合分析：1回のAPI呼び出しで分析＋口語訳＋INFO取得
        analysis, casual, info = await GeminiAnalyzer.analyze(sentence)
        
        if not casual:
            logger.warning("分析失敗")
            return None
        
        logger.info(f"✓ 統合分析完了（API呼び出し1回）")
        
        # 第三者視点のフォーマット（シンプル版）
        # content: casual（口語訳）、supplement: info（背景情報）、commentary: analysis（分析）
        result_text = SportsCommentaryFormatter.format_with_supplements(
            content=casual,
            supplement=info,
            commentary=analysis,
            speaker=speaker
        )
        
        # 履歴に追加
        keywords = SentenceHistory._extract_keywords(sentence)
        self.history.add(sentence, keywords)
        
        return GeneratedText(
            text=result_text,
            original_query=sentence,
            source="parliament_optimized_single_api_call",
            is_answer=True
        )

    async def generate_from_search_results(
        self,
        query: str,
        search_results: List[str],
        source: str = "general"
    ) -> GeneratedText:
        """検索結果からTTS用テキストを生成"""
        logger.info(f"Generating text from search results for query: {query}")
        summary = await self._summarize_results(search_results)
        template = self.templates.get(source, self.templates["general"])
        generated_text = template.format(content=summary)
        result = GeneratedText(text=generated_text, original_query=query, source=source, is_answer=True)
        logger.info(f"Generated text: {generated_text}")
        return result

    async def generate_from_law_data(
        self,
        query: str,
        law_results: List,
        parliament_results: Optional[List] = None
    ) -> GeneratedText:
        """法律データと国会議事録から複合的にテキストを生成"""
        logger.info(f"Generating text from law data for query: {query}")
        text_parts = []
        if law_results:
            law_summary = await self._summarize_law_results(law_results)
            text_parts.append(f"法律では、{law_summary}")
        if parliament_results:
            parliament_summary = await self._summarize_parliament_results(parliament_results)
            text_parts.append(f"国会での議論によると、{parliament_summary}")
        generated_text = "。".join(text_parts) + "。"
        result = GeneratedText(text=generated_text, original_query=query, source="law_composite", is_answer=True)
        logger.info(f"Generated composite text: {generated_text}")
        return result

    async def generate_error_response(self, query: str) -> GeneratedText:
        """エラー時の応答を生成"""
        error_text = f"申し訳ありません。{query}についての情報を見つけることができませんでした。"
        return GeneratedText(text=error_text, original_query=query, source="error", is_answer=False)

    async def _summarize_results(self, results: List[str]) -> str:
        """検索結果を要約"""
        return results[0][:100] if results else "情報が見つかりません"

    async def _summarize_law_results(self, law_results: List) -> str:
        """法律検索結果を要約"""
        if not law_results:
            return ""
        return f"{law_results[0].title}により定められています"

    async def _summarize_parliament_results(self, parliament_results: List) -> str:
        """国会議事録を要約"""
        if not parliament_results:
            return ""
        first = parliament_results[0]
        return f"{first.speaker}の発言によると{first.title}について述べられています"


# グローバルインスタンス
text_generator = TextGenerator()


async def generate_tts_text(query: str, search_results: List[str], source: str = "general") -> GeneratedText:
    """検索結果からTTS用テキストを生成"""
    return await text_generator.generate_from_search_results(query, search_results, source)


async def generate_law_response(query: str, law_results: List, parliament_results: Optional[List] = None) -> GeneratedText:
    """法律データからテキストを生成"""
    return await text_generator.generate_from_law_data(query, law_results, parliament_results)


async def generate_parliament_summary(sentence: str, speaker: Optional[str] = None) -> Optional[GeneratedText]:
    """国会発言センテンスから面白い要約を生成"""
    return await text_generator.generate_from_parliament_sentence(sentence, speaker)
