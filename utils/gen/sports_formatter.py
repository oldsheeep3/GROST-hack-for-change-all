"""
第三者視点での政治解説フォーマッター
発言内容の分析・補足・コメントをまとめるロジック
"""

import logging
import random
from typing import Optional

logger = logging.getLogger(__name__)


class SportsCommentaryFormatter:
    """第三者視点での政治解説フォーマット処理"""

    # 第三者視点での解説導入フレーズ
    ANALYSIS_PREFIXES = [
        "こちらが注目ポイントです。",
        "重要な発言が出ました。",
        "ここで政策の動きが見えます。",
        "注視すべき発言ですね。",
        "背景を見ていきましょう。",
        "詳しく分析してみます。",
        "政治的な流れが見えてきました。",
        "内容を整理してみます。",
        "注目の発言内容です。",
        "重要な指摘がありました。",
    ]

    @staticmethod
    def format_with_supplements(
        content: str,
        supplement: str,
        commentary: str,
        speaker: Optional[str] = None
    ) -> str:
        """
        分析内容 + 補足 + コメントをフォーマット（第三者視点）
        
        Args:
            content: 発言内容の分析（思考結果）
            supplement: 政治的背景・補足説明
            commentary: 第三者としての分析コメント
            speaker: 発言者名
            
        Returns:
            フォーマット済みテキスト
        """
        # 第三者視点の解説導入フレーズ
        prefix = random.choice(SportsCommentaryFormatter.ANALYSIS_PREFIXES)
        
        # 発言者情報を追加
        if speaker:
            prefix = f"{prefix} （{speaker}）"
        
        # 文末を整える
        content_end = "。" if not content.endswith(('。', '！', '？')) else ""
        supplement_end = "。" if not supplement.endswith(('。', '！', '？')) else ""
        commentary_end = "。" if not commentary.endswith(('。', '！', '？')) else ""
        
        # 結合：第三者視点での客観的な解説フォーマット
        result = f"{prefix} {content}{content_end} 背景：{supplement}{supplement_end} 分析：{commentary}{commentary_end}"
        
        logger.info(f"フォーマット完了: {result[:60]}...")
        
        return result
