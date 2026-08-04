-- 数据库初始化脚本
-- 在 psql 中运行: psql -U postgres -f setup_db.sql

CREATE DATABASE rag_qa;

\c rag_qa

CREATE EXTENSION IF NOT EXISTS vector;

-- 验证
SELECT 'Database and pgvector extension created successfully!' AS status;
