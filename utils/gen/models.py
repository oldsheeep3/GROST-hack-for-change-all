"""
データモデル・型定義
"""

from dataclasses import dataclass


@dataclass
class GeneratedText:
    """生成されたTTS用テキスト"""
    text: str
    original_query: str
    source: str
    is_answer: bool = True
