"""智能文本分块策略"""

from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import settings


def get_text_splitter() -> RecursiveCharacterTextSplitter:
    """获取通用文本分块器

    针对中文电商场景优化：
    - chunk_size=512 字符 (~150 中文汉字)
    - chunk_overlap=64 字符 (12.5% 重叠)
    - 分隔符优先级: Markdown标题 → 段落 → 中文标点 → 英文标点
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=[
            "\n## ",            # Markdown H2
            "\n### ",           # Markdown H3
            "\n",               # 段落
            "。",               # 中文句号
            ". ",               # 英文句号
            "；",               # 中文分号
            "！", "？",         # 中文标点
            " ",                # 空格兜底
        ],
        length_function=len,
    )


def format_csv_product(row: dict) -> str:
    """将 CSV 的一行商品数据格式化为结构化文本"""
    parts = []
    for key, value in row.items():
        parts.append(f"{key}: {value}")
    return " | ".join(parts)
