/** 用户管理页面 */

"use client";

import { useEffect, useState } from "react";
import { Table, Tag, Switch, Typography, App } from "antd";
import api from "@/lib/api";

const { Title } = Typography;

interface User {
  id: string;
  username: string;
  role: string;
  is_active: boolean;
}

export default function UserManagementPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const { message } = App.useApp();

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/users", { params: { page_size: 100 } });
      setUsers(data.users);
    } catch {
      message.error("获取用户列表失败");
    }
    setLoading(false);
  };

  useEffect(() => { fetchUsers(); }, []);

  const handleToggleStatus = async (userId: string, checked: boolean) => {
    try {
      const formData = new FormData();
      formData.append("is_active", String(checked));
      await api.patch(`/admin/users/${userId}/status`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      message.success(`用户已${checked ? "启用" : "禁用"}`);
      fetchUsers();
    } catch {
      message.error("操作失败");
    }
  };

  const columns = [
    { title: "用户名", dataIndex: "username", key: "username" },
    {
      title: "角色", dataIndex: "role", key: "role",
      render: (role: string) => (
        <Tag color={role === "admin" ? "gold" : "blue"}>{role === "admin" ? "管理员" : "普通用户"}</Tag>
      ),
    },
    {
      title: "状态", dataIndex: "is_active", key: "is_active",
      render: (active: boolean, record: User) => (
        <Switch
          checked={active}
          onChange={(checked) => handleToggleStatus(record.id, checked)}
          checkedChildren="启用"
          unCheckedChildren="禁用"
        />
      ),
    },
  ];

  return (
    <div>
      <Title level={3}>用户管理</Title>
      <Table dataSource={users} columns={columns} rowKey="id" loading={loading} />
    </div>
  );
}
