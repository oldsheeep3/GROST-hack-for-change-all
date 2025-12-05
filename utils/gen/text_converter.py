"""
テキスト変換・整形処理（削減版）
カジュアル変換は GeminiAnalyzer の統合プロンプトで行うため削除
"""

import logging

logger = logging.getLogger(__name__)


class TextConverter:
    """テキスト変換・整形処理（削減版）"""

    @staticmethod
    def is_meaningless(text: str) -> bool:
        """
        意味のないセンテンスかチェック
        
        Args:
            text: テキスト
            
        Returns:
            意味がない場合True
        """
        import re
        
        meaningless_patterns = [
            r'^(はい|いいえ|そうです|違います)。?$',
            r'^(ありがとう|感謝).*$',
            r'^(えー|あの|その).*$',
            r'^[。、]+$',
        ]
        
        for pattern in meaningless_patterns:
            if re.match(pattern, text.strip()):
                return True
        
        return False
