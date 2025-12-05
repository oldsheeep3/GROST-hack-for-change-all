"""
統合Geminiコンポーネント（API呼び出し3回に削減）
- 呼び出し1: 発言分析＋口語訳＋INFO出力（複合）
- 呼び出し2-3: 追加情報が必要な場合のみ使用
"""

import logging
import json
from typing import Optional, Tuple, Dict, Any

logger = logging.getLogger(__name__)


class GeminiAnalyzer:
    """統合Geminiアナライザー（API呼び出し最小化）"""

    # 統合プロンプト：分析＋口語訳＋INFO出力を1回で処理
    UNIFIED_ANALYSIS_PROMPT_TEMPLATE = (
        "次の国会発言を分析してください。以下のJSON形式で出力してください。\n"
        "\n"
        "{{\n"
        '  "analysis": "この発言の主なメッセージ・政治的狙いを1-2文で客観的に分析",\n'
        '  "casual": "上記分析を一般視聴者向けのカジュアルな日本語で親しみやすく解説（1-2文）",\n'
        '  "info": "この発言に関連する重要な情報・背景・政治的意味（簡潔に）"\n'
        "}}\n"
        "\n"
        "発言: {sentence}"
    )

    # より詳しい背景情報が必要な場合（オプション）
    SUPPLEMENT_PROMPT_TEMPLATE = (
        "次の発言の政治的背景について、第三者として詳しく解説してください。\n"
        "発言: {sentence}"
    )

    # 追加のコメント・分析が必要な場合（オプション）
    ADDITIONAL_COMMENTARY_PROMPT_TEMPLATE = (
        "次の発言について、政治的影響・今後の展開を予想してください。\n"
        "発言: {sentence}"
    )

    @staticmethod
    async def analyze(sentence: str) -> Tuple[str, str, str]:
        """
        1回のAPI呼び出しで分析＋口語訳＋INFO出力を取得
        
        Args:
            sentence: 分析対象の発言
            
        Returns:
            (analysis, casual, info)
        """
        from utils.search.net import search_with_gemini
        from utils.gen.sentence_history import SentenceHistory
        
        prompt = GeminiAnalyzer.UNIFIED_ANALYSIS_PROMPT_TEMPLATE.format(sentence=sentence)
        
        try:
            keywords = SentenceHistory._extract_keywords(sentence)
            result = await search_with_gemini(prompt, keywords)
            
            response_text = result.results[0] if result.results else "{}"
            
            # JSON を抽出（```json ... ``` または直接JSON）
            analysis_data = _extract_json(response_text)
            
            analysis = analysis_data.get("analysis", "")
            casual = analysis_data.get("casual", "")
            info = analysis_data.get("info", "")
            
            # すべてのフィールドが取得できた場合は成功
            if analysis and casual and info:
                logger.info(f"✓ 統合分析完了（1回のAPI呼び出し）: analysis={analysis[:30]}..., casual={casual[:30]}..., info={info[:30]}...")
                return analysis, casual, info
            
            # JSONパース失敗またはフィールド不足の場合：レスポンスをそのまま使用
            if "Mock response" in response_text:
                # API呼び出し失敗時のフォールバック
                logger.warning(f"API呼び出し失敗（モック応答）")
                return response_text[:80], response_text[:80], response_text[:100]
            else:
                # 通常のレスポンスだが JSON パース失敗：レスポンステキストを分割
                logger.warning(f"JSON パース失敗: {response_text[:100]}")
                return response_text[:80], response_text[:80], response_text[:100]
            
        except Exception as e:
            logger.error(f"統合分析エラー: {e}")
            return "", "", ""

    @staticmethod
    async def get_supplement(sentence: str) -> str:
        """
        詳しい背景情報が必要な場合にのみ呼び出す（オプション）
        
        Args:
            sentence: 分析対象の発言
            
        Returns:
            背景説明テキスト
        """
        from utils.search.net import search_with_gemini
        from utils.gen.sentence_history import SentenceHistory
        
        prompt = GeminiAnalyzer.SUPPLEMENT_PROMPT_TEMPLATE.format(sentence=sentence)
        
        try:
            keywords = SentenceHistory._extract_keywords(sentence)
            result = await search_with_gemini(prompt, keywords)
            return result.results[0] if result.results else "背景情報取得失敗"
        except Exception as e:
            logger.error(f"背景情報取得エラー: {e}")
            return "背景情報取得失敗"

    @staticmethod
    async def get_additional_commentary(sentence: str) -> str:
        """
        追加コメント・分析が必要な場合にのみ呼び出す（オプション）
        
        Args:
            sentence: 分析対象の発言
            
        Returns:
            追加コメントテキスト
        """
        from utils.search.net import search_with_gemini
        from utils.gen.sentence_history import SentenceHistory
        
        prompt = GeminiAnalyzer.ADDITIONAL_COMMENTARY_PROMPT_TEMPLATE.format(sentence=sentence)
        
        try:
            keywords = SentenceHistory._extract_keywords(sentence)
            result = await search_with_gemini(prompt, keywords)
            return result.results[0] if result.results else "追加コメント取得失敗"
        except Exception as e:
            logger.error(f"追加コメント取得エラー: {e}")
            return "追加コメント取得失敗"


def _extract_json(text: str) -> Dict[str, Any]:
    """
    テキストからJSON部分を抽出してパース
    ```json ... ``` または直接JSON形式に対応
    
    Args:
        text: レスポンステキスト
        
    Returns:
        パースされたJSON辞書
    """
    import re
    
    # ```json ... ``` の形式を探す
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if json_match:
        json_str = json_match.group(1)
    else:
        # 直接JSON形式の場合
        json_match = re.search(r'(\{.*?\})', text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            return {}
    
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        logger.warning(f"JSON パースエラー: {json_str[:100]}")
        return {}
