"""文档加载器 - 支持 PDF/Word/CSV/MD/TXT

轻量级实现，避免 unstructured 与 Python 3.14 的兼容问题
"""

import csv
import os

from langchain_core.documents import Document as LCDocument
from langchain_community.document_loaders import PyMuPDFLoader, Docx2txtLoader


def _load_txt(file_path: str) -> list[LCDocument]:
    """加载纯文本文件"""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    return [LCDocument(page_content=text, metadata={"source": file_path})]


def _load_markdown(file_path: str) -> list[LCDocument]:
    """加载 Markdown 文件（轻量解析，不依赖 unstructured）"""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    # 按标题分割 Markdown
    import re
    sections = re.split(r"\n(?=#{1,4}\s)", text)

    documents = []
    for i, section in enumerate(sections):
        if section.strip():
            # 提取标题作为元数据
            title_match = re.match(r"^#{1,4}\s+(.+)", section)
            section_title = title_match.group(1).strip() if title_match else ""

            documents.append(
                LCDocument(
                    page_content=section.strip(),
                    metadata={
                        "source": file_path,
                        "section_title": section_title,
                        "section_index": i,
                    },
                )
            )
    return documents


def _load_csv(file_path: str) -> list[LCDocument]:
    """加载 CSV 文件，每行作为一个文档"""
    documents = []
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            # 格式化行为结构化文本
            parts = []
            for key, value in row.items():
                parts.append(f"{key}: {value}")
            text = " | ".join(parts)

            documents.append(
                LCDocument(
                    page_content=text,
                    metadata={
                        "source": file_path,
                        "row_index": i,
                        "columns": list(row.keys()),
                    },
                )
            )
    return documents


def load_document(file_path: str, file_type: str) -> list[LCDocument]:
    """根据文件类型选择对应的加载器

    Args:
        file_path: 文件路径
        file_type: 文件类型 (pdf/txt/csv/md/docx)

    Returns:
        list[Document]: LangChain Document 列表
    """
    ext = file_type.lower()
    filename = os.path.basename(file_path)

    if ext in ("md", "markdown"):
        return _load_markdown(file_path)
    elif ext == "txt":
        return _load_txt(file_path)
    elif ext == "csv":
        return _load_csv(file_path)
    elif ext == "pdf":
        loader = PyMuPDFLoader(file_path)
    elif ext == "docx":
        loader = Docx2txtLoader(file_path)
    else:
        raise ValueError(f"不支持的文件类型: {file_type}")

    docs = loader.load()
    # 添加文件名到元数据
    for doc in docs:
        doc.metadata["filename"] = filename
    return docs
