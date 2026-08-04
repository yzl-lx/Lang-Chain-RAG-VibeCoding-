"""后台任务 - Windows 兼容方案

使用 asyncio.create_task 替代 Celery，
无需额外安装 Redis/RabbitMQ。
文档处理逻辑见 document_tasks.py
"""
