/** 个人中心 - 修改密码 */

"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Layout, Card, Form, Input, Button, Typography, App, Space, Descriptions,
} from "antd";
import { ArrowLeftOutlined, LockOutlined, UserOutlined } from "@ant-design/icons";
import Link from "next/link";
import { useAuthStore } from "@/stores/authStore";

const { Title } = Typography;
const { Content } = Layout;

export default function ProfilePage() {
  const [loading, setLoading] = useState(false);
  const { user, changePassword } = useAuthStore();
  const { message } = App.useApp();
  const [form] = Form.useForm();
  const router = useRouter();

  if (!user) {
    router.replace("/login");
    return null;
  }

  const onFinish = async (values: { oldPassword: string; newPassword: string }) => {
    setLoading(true);
    try {
      await changePassword(values.oldPassword, values.newPassword);
      message.success("密码修改成功，请重新登录");
      form.resetFields();
      // 退出登录
      const { logout } = useAuthStore.getState();
      await logout();
      router.push("/login");
    } catch (err: any) {
      message.error(err.response?.data?.detail || "修改失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout style={{ height: "100vh", background: "#f5f5f5" }}>
      <Content style={{ maxWidth: 600, margin: "40px auto", padding: 24 }}>
        <Link href="/chat">
          <Button icon={<ArrowLeftOutlined />} type="text" style={{ marginBottom: 16 }}>
            返回问答
          </Button>
        </Link>

        <Card title="个人中心">
          <Descriptions column={1} style={{ marginBottom: 24 }}>
            <Descriptions.Item label={<><UserOutlined /> 用户名</>}>
              {user.username}
            </Descriptions.Item>
            <Descriptions.Item label="角色">
              {user.role === "admin" ? "管理员" : "普通用户"}
            </Descriptions.Item>
          </Descriptions>

          <Title level={5}><LockOutlined /> 修改密码</Title>
          <Form form={form} onFinish={onFinish} layout="vertical">
            <Form.Item
              name="oldPassword"
              label="旧密码"
              rules={[{ required: true, message: "请输入旧密码" }]}
            >
              <Input.Password />
            </Form.Item>
            <Form.Item
              name="newPassword"
              label="新密码"
              rules={[
                { required: true, message: "请输入新密码" },
                { min: 6, message: "密码至少 6 个字符" },
              ]}
            >
              <Input.Password />
            </Form.Item>
            <Form.Item
              name="confirmPassword"
              label="确认新密码"
              dependencies={["newPassword"]}
              rules={[
                { required: true, message: "请确认新密码" },
                ({ getFieldValue }) => ({
                  validator(_, value) {
                    if (!value || getFieldValue("newPassword") === value) {
                      return Promise.resolve();
                    }
                    return Promise.reject(new Error("两次输入的密码不一致"));
                  },
                }),
              ]}
            >
              <Input.Password />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" loading={loading}>
                修改密码
              </Button>
            </Form.Item>
          </Form>
        </Card>
      </Content>
    </Layout>
  );
}
