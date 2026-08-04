/** 会话侧边栏组件 — 会话列表管理 + 用户信息 */

"use client";

import { useRouter } from "next/navigation";
import {
  Layout, Button, List, Typography, Space, Tag,
  Avatar, Dropdown, Empty,
} from "antd";
import {
  PlusOutlined, MessageOutlined, DeleteOutlined, LogoutOutlined,
  UserOutlined, SettingOutlined, CrownOutlined,
} from "@ant-design/icons";
import { useAuthStore } from "@/stores/authStore";
import { useSessionStore, Session } from "@/stores/sessionStore";
import dayjs from "dayjs";

const { Sider } = Layout;
const { Text } = Typography;

interface SessionSidebarProps {
  currentSessionId: string | null;
  onSelectSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
  onNewChat: () => void;
}

/** 会话侧边栏：新建按钮 + 会话列表 + 用户下拉菜单 */
export default function SessionSidebar({
  currentSessionId,
  onSelectSession,
  onDeleteSession,
  onNewChat,
}: SessionSidebarProps) {
  const router = useRouter();
  const { user, logout } = useAuthStore();
  const { sessions } = useSessionStore();

  /** 退出登录 */
  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  // 用户下拉菜单项
  const userMenuItems = [
    { key: "profile", icon: <SettingOutlined />, label: "个人中心", onClick: () => router.push("/profile") },
    ...(user?.role === "admin"
      ? [{ key: "admin", icon: <CrownOutlined />, label: "管理后台", onClick: () => router.push("/admin/kb") }]
      : []),
    { type: "divider" as const },
    { key: "logout", icon: <LogoutOutlined />, label: "退出登录", onClick: handleLogout },
  ];

  return (
    <Sider width={280} style={{ background: "#f5f5f5", borderRight: "1px solid #e8e8e8" }}>
      {/* 新建会话按钮 */}
      <div style={{ padding: "16px", borderBottom: "1px solid #e8e8e8" }}>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          block
          onClick={onNewChat}
        >
          新建会话
        </Button>
      </div>

      {/* 会话列表 */}
      <div style={{ flex: 1, overflow: "auto", padding: "8px" }}>
        <List
          dataSource={sessions}
          renderItem={(session: Session) => (
            <List.Item
              key={session.id}
              onClick={() => onSelectSession(session.id)}
              style={{
                cursor: "pointer",
                padding: "10px 12px",
                borderRadius: 8,
                marginBottom: 4,
                background: currentSessionId === session.id ? "#e6f4ff" : "transparent",
              }}
              actions={[
                <Button
                  key="delete"
                  type="text"
                  size="small"
                  icon={<DeleteOutlined />}
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteSession(session.id);
                  }}
                />,
              ]}
            >
              <List.Item.Meta
                avatar={<MessageOutlined />}
                title={
                  <Text ellipsis style={{ maxWidth: 160 }}>
                    {session.title}
                  </Text>
                }
                description={
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {dayjs(session.updated_at).format("MM-DD HH:mm")}
                  </Text>
                }
              />
            </List.Item>
          )}
          locale={{ emptyText: <Empty description="暂无会话" /> }}
        />
      </div>

      {/* 用户信息 + 下拉菜单 */}
      <div style={{ padding: "12px 16px", borderTop: "1px solid #e8e8e8" }}>
        <Dropdown menu={{ items: userMenuItems }} placement="topRight">
          <Space style={{ cursor: "pointer" }}>
            <Avatar icon={<UserOutlined />} size="small" />
            <div>
              <Text strong style={{ fontSize: 14 }}>{user?.username}</Text>
              {user?.role === "admin" && (
                <Tag color="gold" style={{ marginLeft: 4, fontSize: 10 }}>管理员</Tag>
              )}
            </div>
          </Space>
        </Dropdown>
      </div>
    </Sider>
  );
}
