"""
STTから取得した文字列を解析するモジュール
"""

import logging
import re
from dataclasses import dataclass
from typing import Optional, List

logger = logging.getLogger(__name__)


@dataclass
class AnalyzedQuery:
    """解析されたクエリ"""
    original_text: str
    keywords: List[str]
    query_type: str  # "法律", "法令", "国会", "一般" など
    confidence: float


class TextAnalyzer:
    """テキスト解析エンジン"""

    def __init__(self):
        """初期化"""
        self.keywords = {}
        self.patterns = {
            "law": r"(法律|法令|条例|規定)",
            "parliament": r"(国会|議会|議事)",
            "politics": r"(政治|選挙|政党)",
            "economy": r"(経済|予算|税務)",
        }
        logger.info("TextAnalyzer initialized")

    def analyze_text(self, text: str) -> AnalyzedQuery:
        """
        テキストを解析
        
        Args:
            text: 分析するテキスト
            
        Returns:
            AnalyzedQuery: 解析結果
        """
        logger.info(f"Analyzing text: {text}")
        
        # キーワード抽出
        keywords = self._extract_keywords(text)
        
        # クエリタイプ判定
        query_type = self._detect_query_type(text)
        
        # 信頼度計算
        confidence = self._calculate_confidence(text, keywords)
        
        analyzed = AnalyzedQuery(
            original_text=text,
            keywords=keywords,
            query_type=query_type,
            confidence=confidence
        )
        
        logger.info(f"Analysis result: {analyzed}")
        return analyzed

    def _extract_keywords(self, text: str) -> List[str]:
        """
        テキストからキーワードを抽出
        
        Args:
            text: テキスト
            
        Returns:
            キーワードのリスト
        """
        # シンプルな単語分割（実装例）
        # 実際にはMeCabなどの形態素解析器を使用することを推奨
        keywords = []
        
        # 括弧内の内容を抽出
        bracket_content = re.findall(r"[（(]([^)）]+)[)）]", text)
        keywords.extend(bracket_content)
        
        # 3文字以上の単語を抽出（日本語対応）
        words = re.findall(r"\w{3,}|[\u4e00-\u9fff]{2,}", text)
        keywords.extend(words)
        
        return list(set(keywords))[:10]  # 重複削除と最大10個に制限

    def _detect_query_type(self, text: str) -> str:
        """
        クエリタイプを判定
        
        Args:
            text: テキスト
            
        Returns:
            クエリタイプ
        """
        for query_type, pattern in self.patterns.items():
            if re.search(pattern, text):
                logger.info(f"Query type detected: {query_type}")
                return query_type
        
        return "general"

    def _calculate_confidence(self, text: str, keywords: List[str]) -> float:
        """
        信頼度を計算
        
        Args:
            text: テキスト
            keywords: キーワード
            
        Returns:
            信頼度（0.0～1.0）
        """
        # テキスト長とキーワード数で信頼度を計算
        text_length_score = min(len(text) / 100, 1.0)
        keyword_score = min(len(keywords) / 5, 1.0)
        
        confidence = (text_length_score + keyword_score) / 2
        return min(confidence, 1.0)

    def is_question(self, text: str) -> bool:
        """
        質問文かどうかを判定
        
        Args:
            text: テキスト
            
        Returns:
            質問フラグ
        """
        return bool(re.search(r"[？?]\s*$", text))

    def is_command(self, text: str) -> bool:
        """
        命令文かどうかを判定
        
        Args:
            text: テキスト
            
        Returns:
            命令フラグ
        """
        return bool(re.search(r"[。！!]\s*$", text))


# グローバルインスタンス
text_analyzer = TextAnalyzer()


def analyze_script(text: str) -> AnalyzedQuery:
    """
    スクリプトを解析
    
    Args:
        text: スクリプトテキスト
        
    Returns:
        AnalyzedQuery: 解析結果
    """
    return text_analyzer.analyze_text(text)