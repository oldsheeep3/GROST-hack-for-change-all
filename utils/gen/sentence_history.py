"""
センテンス履歴管理（重複回避用）
"""

import logging
from typing import List, Set
from dataclasses import dataclass
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)


@dataclass
class KeywordSet:
    """キーワードセット"""
    keywords: Set[str]
    timestamp: datetime


class SentenceHistory:
    """センテンス履歴管理（重複回避用）"""
    
    def __init__(self, expiry_seconds: int = 300):
        """
        Args:
            expiry_seconds: 履歴の有効期限（秒）
        """
        self.history: List[tuple[str, datetime]] = []
        self.expiry_seconds = expiry_seconds
        self.used_keywords: Set[str] = set()
    
    def add(self, text: str, keywords: List[str]):
        """履歴に追加"""
        self.history.append((text, datetime.now()))
        self.used_keywords.update(keywords)
        self._cleanup()
    
    def is_similar(self, text: str, threshold: float = 0.6) -> bool:
        """類似チェック"""
        self._cleanup()
        
        # キーワード抽出
        new_keywords = set(self._extract_keywords(text))
        
        if not new_keywords:
            return False
        
        # 最近使ったキーワードとの重複率をチェック
        if self.used_keywords:
            overlap = len(new_keywords & self.used_keywords)
            similarity = overlap / len(new_keywords)
            return similarity > threshold
        
        return False
    
    @staticmethod
    def _extract_keywords(text: str) -> List[str]:
        """キーワード抽出（名詞・重要語句）"""
        # 助詞・助動詞を除外して重要語句を抽出
        stop_words = {'は', 'が', 'を', 'に', 'で', 'と', 'から', 'まで', 
                     'より', 'へ', 'の', 'も', 'や', 'か', 'など',
                     'です', 'ます', 'ました', 'でした', 'である', 'ある',
                     'こと', 'もの', 'として', 'について', 'により'}
        
        words = re.findall(r'[ぁ-んァ-ヶー一-龥]+', text)
        keywords = [w for w in words if len(w) >= 2 and w not in stop_words]
        return keywords[:10]  # 最大10個
    
    def _cleanup(self):
        """期限切れ履歴を削除"""
        cutoff = datetime.now() - timedelta(seconds=self.expiry_seconds)
        self.history = [(text, ts) for text, ts in self.history if ts > cutoff]
        
        # キーワードもリセット
        if not self.history:
            self.used_keywords.clear()
