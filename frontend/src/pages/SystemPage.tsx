import React, { useState, useEffect } from "react";
import { Card, Table, Button, Modal, Form, Input, Select, Space, Tag, message, Tabs, Descriptions } from "antd";
import { PlusOutlined, EditOutlined, DeleteOutlined, UserOutlined, TeamOutlined, SafetyOutlined } from "@ant-design/icons";
import { userApi, roleApi, getStoredUser } from "../api/enterpriseApi";

const { Option } = Select;

const SystemPage: React.FC = () => {
  const [users, setUsers] = useState<any[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [permissions, setPermissions] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [userModal, setUserModal] = useState(false);
  const [editModal, setEditModal] = useState<any>(null);
  const [userForm] = Form.useForm();
  const currentUser = getStoredUser();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [userData, roleData, permData] = await Promise.all([
        userApi.list(),
        roleApi.listRoles(),
        roleApi.listPermissions(),
      ]);
      setUsers(userData.users);
      setRoles(roleData);
      setPermissions(permData);
    } catch (e) {
      message.error("加载数据失败");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async (values: any) => {
    try {
      await userApi.create({
        username: values.username,
        password: values.password,
        role: values.role,
        real_name: values.real_name,
        email: values.email,
        tenant_id: values.tenant_id,
      });
      message.success("用户创建成功");
      setUserModal(false);
      userForm.resetFields();
      loadData();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || "创建失败");
    }
  };

  const handleDeleteUser = async (userId: string) => {
    Modal.confirm({
      title: "确认删除",
      content: "确定要删除此用户吗？",
      okType: "danger",
      onOk: async () => {
        try {
          await userApi.remove(userId);
          message.success("用户已删除");
          loadData();
        } catch (e) {
          message.error("删除失败");
        }
      },
    });
  };

  const handleUpdateRolePermissions = async (roleName: string, permissionIds: string[]) => {
    try {
      await roleApi.updateRolePermissions(roleName, permissionIds);
      message.success("权限更新成功");
      loadData();
    } catch (e) {
      message.error("权限更新失败");
    }
  };

  const getRoleTag = (role: string) => {
    const colors: Record<string, string> = {
      admin: "red",
      manager: "blue",
      operator: "green",
      analyst: "orange",
    };
    return <Tag color={colors[role] || "default"}>{role}</Tag>;
  };

  return (
    <div>
      <h2 style={{ marginBottom: 16 }}>系统管理</h2>

      <Tabs
        items={[
          {
            key: "users",
            label: (
              <span>
                <UserOutlined /> 用户管理
              </span>
            ),
            children: (
              <Card
                extra={
                  <Button
                    type="primary"
                    icon={<PlusOutlined />}
                    onClick={() => setUserModal(true)}
                  >
                    创建用户
                  </Button>
                }
              >
                <Table
                  dataSource={users}
                  rowKey="id"
                  loading={loading}
                  columns={[
                    { title: "用户名", dataIndex: "username", key: "username" },
                    { title: "姓名", dataIndex: "real_name", key: "real_name" },
                    {
                      title: "角色",
                      dataIndex: "role",
                      key: "role",
                      render: getRoleTag,
                    },
                    { title: "邮箱", dataIndex: "email", key: "email" },
                    {
                      title: "状态",
                      dataIndex: "status",
                      key: "status",
                      render: (v: string) => (
                        <Tag color={v === "active" ? "green" : "red"}>{v}</Tag>
                      ),
                    },
                    {
                      title: "最后登录",
                      dataIndex: "last_login",
                      key: "last_login",
                      render: (v: string) => (v ? new Date(v).toLocaleString("zh-CN") : "-"),
                    },
                    {
                      title: "操作",
                      key: "action",
                      render: (_: any, record: any) =>
                        record.id !== currentUser?.user_id ? (
                          <Button
                            danger
                            size="small"
                            icon={<DeleteOutlined />}
                            onClick={() => handleDeleteUser(record.id)}
                          >
                            删除
                          </Button>
                        ) : null,
                    },
                  ]}
                />
              </Card>
            ),
          },
          {
            key: "roles",
            label: (
              <span>
                <TeamOutlined /> 角色权限
              </span>
            ),
            children: (
              <Card>
                <Space direction="vertical" style={{ width: "100%" }}>
                  {roles.map((role) => (
                    <Card
                      key={role.id}
                      title={
                        <Space>
                          <Tag color="blue">{role.name}</Tag>
                          <span style={{ color: "#666", fontSize: 12 }}>
                            {role.description}
                          </span>
                        </Space>
                      }
                      size="small"
                    >
                      <Form.Item
                        label="权限配置"
                        style={{ marginBottom: 0 }}
                      >
                        <Select
                          mode="multiple"
                          defaultValue={role.permissions}
                          style={{ width: "100%", minHeight: 40 }}
                          placeholder="选择权限"
                          onChange={(values) =>
                            handleUpdateRolePermissions(role.name, values)
                          }
                        >
                          {permissions.map((perm) => (
                            <Option key={perm.code} value={perm.code}>
                              {perm.name} ({perm.code})
                            </Option>
                          ))}
                        </Select>
                      </Form.Item>
                    </Card>
                  ))}
                </Space>
              </Card>
            ),
          },
          {
            key: "audit",
            label: (
              <span>
                <SafetyOutlined /> 审计日志
              </span>
            ),
            children: (
              <Card>
                <Descriptions column={1} bordered size="small">
                  <Descriptions.Item label="说明">
                    审计日志接口记录了所有关键操作，包括：用户登录、权限变更、数据修改等。
                    可通过 API 端点 <code>/api/auth/audit-logs</code> 查询。
                  </Descriptions.Item>
                  <Descriptions.Item label="当前用户">
                    {currentUser?.username} ({currentUser?.role})
                  </Descriptions.Item>
                  <Descriptions.Item label="权限数">
                    {currentUser?.permissions?.length || 0}
                  </Descriptions.Item>
                </Descriptions>
              </Card>
            ),
          },
        ]}
      />

      {/* 创建用户弹窗 */}
      <Modal
        title="创建用户"
        open={userModal}
        onCancel={() => setUserModal(false)}
        footer={null}
        width={500}
      >
        <Form form={userForm} onFinish={handleCreateUser} layout="vertical" initialValues={{ role: 'operator' }}>
          <Form.Item name="username" label="用户名" rules={[{ required: true }]}>
            <Input placeholder="请输入用户名" />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true }]}>
            <Input.Password placeholder="请输入密码" />
          </Form.Item>
          <Form.Item name="role" label="角色" rules={[{ required: true }]}>
            <Select>
              <Option value="admin">管理员</Option>
              <Option value="manager">运营经理</Option>
              <Option value="operator">运营员工</Option>
              <Option value="analyst">数据分析师</Option>
            </Select>
          </Form.Item>
          <Form.Item name="real_name" label="姓名">
            <Input placeholder="请输入姓名" />
          </Form.Item>
          <Form.Item name="email" label="邮箱">
            <Input placeholder="请输入邮箱" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              创建
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default SystemPage;
