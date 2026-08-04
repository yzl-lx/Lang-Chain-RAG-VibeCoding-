"""文档摄入任务 - 解析 → 分块 → 嵌入 → 存储

Windows 兼容方案：使用 asyncio.create_task 异步执行，无需 Celery/RabbitMQ
"""

import os
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from app.core.database import async_session_factory
from app.models.document import Document
from app.rag.loader import load_document
from app.rag.splitter import get_text_splitter
from app.rag.embeddings import get_embeddings
from app.rag.vector_store import add_chunks_to_store


async def process_document_sync(document_id: str):
    """异步处理文档（通过 asyncio.create_task 在后台运行）

    处理流程: 加载 → 分块 → 嵌入 → 存储
    """
    async with async_session_factory() as session:
        try:
            # 1. 获取文档记录
            document = await session.get(Document, UUID(document_id))
            if not document:
                print(f"[文档处理] 文档不存在: {document_id}")
                return

            # 标记处理中
            document.status = "processing"
            await session.commit()
            print(f"[文档处理] 开始处理: {document.filename}")

            # 2. 加载文档
            file_path = document.file_path
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")

            raw_docs = load_document(file_path, document.file_type)
            print(f"[文档处理] 加载完成: {len(raw_docs)} 个原始文档")

            # 3. 智能分块
            splitter = get_text_splitter()
            chunks = splitter.split_documents(raw_docs)
            print(f"[文档处理] 分块完成: {len(chunks)} 个分块")

            # 4. 为每个分块添加元数据
            chunk_data = []
            for i, chunk in enumerate(chunks):
                chunk_data.append({
                    "content": chunk.page_content,
                    "chunk_index": i,
                    "metadata": {
                        "document_id": str(document.id),
                        "filename": document.filename,
                        "file_type": document.file_type,
                        **chunk.metadata,
                    },
                })

            # 5. 批量嵌入 (每批 25 条)
            embeddings_model = get_embeddings()
            all_embeddings = []
            batch_size = 25

            for i in range(0, len(chunk_data), batch_size):
                batch = chunk_data[i:i + batch_size]
                texts = [c["content"] for c in batch]
                batch_embeddings = embeddings_model.embed_documents(texts)
                all_embeddings.extend(batch_embeddings)
                print(f"[文档处理] 嵌入进度: {min(i + batch_size, len(chunk_data))}/{len(chunk_data)}")

            print(f"[文档处理] 嵌入完成: {len(all_embeddings)} 个向量")

            # 6. 写入 pgvector
            count = await add_chunks_to_store(
                document_id=UUID(document_id),
                chunks=chunk_data,
                embeddings=all_embeddings,
            )

            # 7. 更新文档状态
            document.status = "completed"
            document.chunk_count = count
            document.processed_at = datetime.now(timezone.utc)
            await session.commit()

            print(f"[文档处理] ✅ 完成: {document.filename} ({count} 个分块)")

        except FileNotFoundError as e:
            document.status = "failed"
            document.error_message = str(e)
            await session.commit()
            print(f"[文档处理] ❌ 文件错误: {e}")

        except Exception as e:
            document.status = "failed"
            document.error_message = str(e)
            await session.commit()
            print(f"[文档处理] ❌ 处理失败: {e}")
            import traceback
            traceback.print_exc()
