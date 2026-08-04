/** 系统统计页面 */

"use client";

import { useEffect, useState } from "react";
import { Card, Statistic, Row, Col, Typography, Descriptions, Tag } from "antd";
import {
  FileTextOutlined, ApartmentOutlined, DatabaseOutlined, CheckCircleOutlined,
} from "@ant-design/icons";
import api from "@/lib/api";

const { Title } = Typography;

interface Stats {
  total_documents: number;
  total_chunks: number;
  total_size_bytes: number;
  documents_by_status: Record<string, number>;
  documents_by_type: Record<string, number>;
}

export default function StatsPage() {
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    api.get("/admin/stats").then(({ data }) => setStats(data)).catch(() => {});
  }, []);

  if (!stats) return <Title level={3}>系统统计</Title>;

  return (
    <div>
      <Title level={3}>系统统计</Title>

      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic title="文档总数" value={stats.total_documents} prefix={<FileTextOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="分块总数" value={stats.total_chunks} prefix={<ApartmentOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="总大小" value={`${(stats.total_size_bytes / 1024 / 1024).toFixed(1)} MB`} prefix={<DatabaseOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="已完成文档" value={stats.documents_by_status?.completed || 0} prefix={<CheckCircleOutlined />} valueStyle={{ color: "#52c41a" }} />
          </Card>
        </Col>
      </Row>

      <Row gutter={16}>
        <Col span={12}>
          <Card title="文档状态分布">
            {Object.entries(stats.documents_by_status || {}).map(([status, count]) => (
              <div key={status} style={{ marginBottom: 8 }}>
                <Tag>{status}</Tag>: {count} 个
              </div>
            ))}
          </Card>
        </Col>
        <Col span={12}>
          <Card title="文档类型分布">
            {Object.entries(stats.documents_by_type || {}).map(([type, count]) => (
              <div key={type} style={{ marginBottom: 8 }}>
                <Tag color="blue">{type.toUpperCase()}</Tag>: {count} 个
              </div>
            ))}
          </Card>
        </Col>
      </Row>
    </div>
  );
}
