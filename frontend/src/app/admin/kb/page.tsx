/** 知识库管理页面 */

"use client";

import { useEffect, useState } from "react";
import {
  Table, Button, Upload, Modal, Tag, Space, Typography, App, Card, Statistic, Row, Col,
} from "antd";
import { UploadOutlined, DeleteOutlined, ReloadOutlined, InboxOutlined } from "@ant-design/icons";
import type { UploadProps } from "antd";
import api from "@/lib/api";
import dayjs from "dayjs";

const { Title } = Typography;
const { Dragger } = Upload;

interface Document {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  chunk_count: number;
  error_message?: string;
  created_at: string;
  processed_at?: string;
}

interface Stats {
  total_documents: number;
  total_chunks: number;
  total_size_bytes: number;
  documents_by_status: Record<string, number>;
  documents_by_type: Record<string, number>;
}

const statusMap: Record<string, { color: string; text: string }> = {
  pending: { color: "default", text: "待处理" },
  processing: { color: "processing", text: "处理中" },
  completed: { color: "success", text: "已完成" },
  failed: { color: "error", text: "失败" },
};

export default function KbManagementPage() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const { message, modal } = App.useApp();

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/documents", { params: { page_size: 100 } });
      setDocuments(data.documents);
    } catch {
      message.error("获取文档列表失败");
    }
    setLoading(false);
  };

  const fetchStats = async () => {
    try {
      const { data } = await api.get("/admin/stats");
      setStats(data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    fetchDocuments();
    fetchStats();
  }, []);

  const handleDelete = async (id: string) => {
    modal.confirm({
      title: "确认删除",
      content: "删除后将同时移除所有向量数据，不可恢复",
      onOk: async () => {
        try {
          await api.delete(`/admin/documents/${id}`);
          message.success("已删除");
          fetchDocuments();
          fetchStats();
        } catch {
          message.error("删除失败");
        }
      },
    });
  };

  const uploadProps: UploadProps = {
    name: "file",
    multiple: true,
    showUploadList: true,
    beforeUpload: (file) => {
      const ext = file.name.split(".").pop()?.toLowerCase();
      const allowed = ["pdf", "txt", "csv", "md", "markdown", "docx"];
      if (!ext || !allowed.includes(ext)) {
        message.error(`不支持的文件类型: .${ext}`);
        return Upload.LIST_IGNORE;
      }
      if (file.size > 20 * 1024 * 1024) {
        message.error("文件大小不能超过 20MB");
        return Upload.LIST_IGNORE;
      }
      return true;
    },
    customRequest: async (options) => {
      const { file, onSuccess, onError } = options as any;
      const formData = new FormData();
      formData.append("file", file);

      setUploading(true);
      try {
        const { data } = await api.post("/admin/documents/upload", formData, {
          headers: { "Content-Type": "multipart/form-data" },
        });
        message.success(`${file.name} 上传成功`);
        onSuccess?.({}, file);
        fetchDocuments();
        fetchStats();

        // 轮询文档处理状态，直到完成或失败
        const docId = data.id;
        let tries = 0;
        const maxTries = 30; // 最多轮询 30 次（60 秒）
        while (tries < maxTries) {
          await new Promise((r) => setTimeout(r, 2000));
          try {
            const { data: statusData } = await api.get(`/admin/documents/${docId}/status`);
            if (statusData.status === "completed" || statusData.status === "failed") {
              fetchDocuments();
              fetchStats();
              if (statusData.status === "completed") {
                message.success(`${file.name} 处理完成（${statusData.chunk_count} 个分块）`);
              } else {
                message.error(`${file.name} 处理失败: ${statusData.error_message || "未知错误"}`);
              }
              break;
            }
            // 更新列表显示最新状态
            fetchDocuments();
            fetchStats();
          } catch {
            break; // 查询失败则停止轮询
          }
          tries++;
        }
      } catch (err: any) {
        message.error(`${file.name} 上传失败: ${err.response?.data?.detail || "未知错误"}`);
        onError?.(err);
      }
      setUploading(false);
    },
  };

  const columns = [
    { title: "文件名", dataIndex: "filename", key: "filename", ellipsis: true },
    { title: "类型", dataIndex: "file_type", key: "file_type", width: 80,
      render: (t: string) => <Tag>{t.toUpperCase()}</Tag> },
    { title: "大小", dataIndex: "file_size", key: "file_size", width: 100,
      render: (s: number) => s ? `${(s / 1024).toFixed(1)} KB` : "-" },
    { title: "分块数", dataIndex: "chunk_count", key: "chunk_count", width: 80 },
    { title: "状态", dataIndex: "status", key: "status", width: 100,
      render: (s: string) => {
        const info = statusMap[s] || { color: "default", text: s };
        return <Tag color={info.color}>{info.text}</Tag>;
      } },
    { title: "上传时间", dataIndex: "created_at", key: "created_at", width: 160,
      render: (t: string) => dayjs(t).format("YYYY-MM-DD HH:mm") },
    { title: "操作", key: "actions", width: 80,
      render: (_: any, record: Document) => (
        <Button type="text" danger icon={<DeleteOutlined />} onClick={() => handleDelete(record.id)} />
      ) },
  ];

  return (
    <div>
      <Title level={3}>知识库管理</Title>

      {/* 统计卡片 */}
      {stats && (
        <Row gutter={16} style={{ marginBottom: 24 }}>
          <Col span={6}><Card><Statistic title="文档总数" value={stats.total_documents} /></Card></Col>
          <Col span={6}><Card><Statistic title="分块总数" value={stats.total_chunks} /></Card></Col>
          <Col span={6}><Card><Statistic title="总大小" value={`${(stats.total_size_bytes / 1024 / 1024).toFixed(1)} MB`} /></Card></Col>
          <Col span={6}><Card><Statistic title="已完成" value={stats.documents_by_status?.completed || 0} valueStyle={{ color: "#52c41a" }} /></Card></Col>
        </Row>
      )}

      {/* 上传区域 */}
      <Card style={{ marginBottom: 24 }}>
        <Dragger {...uploadProps} disabled={uploading}>
          <p className="ant-upload-drag-icon"><InboxOutlined /></p>
          <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
          <p className="ant-upload-hint">
            支持 PDF、Word、CSV、Markdown、TXT 文件，单个文件最大 20MB
          </p>
        </Dragger>
        <div style={{ marginTop: 8, textAlign: "right" }}>
          <Button icon={<ReloadOutlined />} onClick={() => { fetchDocuments(); fetchStats(); }}>
            刷新列表
          </Button>
        </div>
      </Card>

      {/* 文档列表 */}
      <Table
        dataSource={documents}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={{ pageSize: 20 }}
      />
    </div>
  );
}
