/** 管理后台布局 */

"use client";

import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { Layout, Menu, Typography, Button, Space, Spin } from "antd";
import {
  DatabaseOutlined, UserOutlined, BarChartOutlined, ArrowLeftOutlined,
} from "@ant-design/icons";
import Link from "next/link";
import { useAuthStore } from "@/stores/authStore";

const { Sider, Content } = Layout;
const { Title } = Typography;

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, isAuthenticated, loading } = useAuthStore();

  useEffect(() => {
    if (!loading) {
      if (!isAuthenticated) {
        router.replace("/login");
      } else if (user?.role !== "admin") {
        router.replace("/chat");
      }
    }
  }, [loading, isAuthenticated, user, router]);

  if (loading || !user || user.role !== "admin") {
    return <div style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "100vh" }}>
      <Spin size="large" />
    </div>;
  }

  const menuItems = [
    { key: "/admin/kb", icon: <DatabaseOutlined />, label: "知识库管理" },
    { key: "/admin/users", icon: <UserOutlined />, label: "用户管理" },
    { key: "/admin/stats", icon: <BarChartOutlined />, label: "系统统计" },
  ];

  return (
    <Layout style={{ height: "100vh" }}>
      <Sider width={240} style={{ background: "#001529" }}>
        <div style={{ padding: "20px 16px", textAlign: "center" }}>
          <Title level={4} style={{ color: "#fff", margin: 0 }}>
            管理后台
          </Title>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[pathname]}
          items={menuItems}
          onClick={({ key }) => router.push(key)}
        />
        <div style={{ position: "absolute", bottom: 16, left: 16, right: 16 }}>
          <Link href="/chat">
            <Button icon={<ArrowLeftOutlined />} block style={{ background: "rgba(255,255,255,0.1)", color: "#fff" }}>
              返回问答
            </Button>
          </Link>
        </div>
      </Sider>
      <Content style={{ padding: 24, overflow: "auto" }}>
        {children}
      </Content>
    </Layout>
  );
}
