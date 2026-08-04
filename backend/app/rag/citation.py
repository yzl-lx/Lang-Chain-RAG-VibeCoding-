"""引用提取与标注"""

import re


class CitationExtractor:
    """从 LLM 回答中提取引用标记 [N] 并构建引用数据"""

    CITATION_PATTERN = re.compile(r"\[(\d+)\]")

    @staticmethod
    def extract_citation_indices(text: str) -> list[int]:
        """提取文本中的引用编号

        Args:
            text: LLM 生成的回答文本

        Returns:
            list[int]: 引用编号列表（去重排序）
        """
        matches = CitationExtractor.CITATION_PATTERN.findall(text)
        indices = sorted(set(int(m) for m in matches))
        return indices

    @staticmethod
    def build_source_context(
        documents: list,
    ) -> str:
        """构建带编号的上下文文本（给 LLM 用）

        Args:
            documents: 检索到的文档列表 (LangChain Document)

        Returns:
            str: 格式化的上下文文本
        """
        context_parts = []
        for i, doc in enumerate(documents, start=1):
            filename = doc.metadata.get("filename", "未知文档")
            section = doc.metadata.get("section_title", "")
            page = doc.metadata.get("page_number", "")

            source_info = f"[来源 {i}] {filename}"
            if section:
                source_info += f" (章节: {section})"
            if page:
                source_info += f" (第{page}页)"

            context_parts.append(f"{source_info}\n{doc.page_content}\n")

        return "\n".join(context_parts)

    @staticmethod
    def clean_answer(text: str) -> str:
        """清理回答文本，保留引用标记但去除多余空白"""
        return text.strip()
