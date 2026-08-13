import React, { useState, useEffect } from "react";
import { Card, Table, Tag, Button, Modal, Form, Input, Select, Space, message, Timeline } from "antd";
import { PlusOutlined, EditOutlined, RollbackOutlined, DeleteOutlined, HistoryOutlined, BulbOutlined } from "@ant-design/icons";
import { promptApi } from "../api/enterpriseApi";

const { TextArea } = Input;
const { Option } = Select;

const PROMPT_AGENTS = [
  { value: "content_agent", label: "内容营销 Agent" },
  { value: "advertising_agent", label: "广告优化 Agent" },
  { value: "sales_agent", label: "销售分析 Agent" },
  { value: "competitive_agent", label: "竞品情报 Agent" },
  { value: "strategy_agent", label: "策略规划 Agent" },
  { value: "user_agent", label: "用户分析 Agent" },
  { value: "report_generator", label: "报告生成 Agent" },
  { value: "supervisor_agent", label: "监督 Agent" },
];

const PromptManagementPage: React.FC = () => {
  const [prompts, setPrompts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState("");
  const [modalVisible, setModalVisible] = useState(false);
  const [editModal, setEditModal] = useState<any>(null);
  const [form] = Form.useForm();

  useEffect(() => {
    loadData();
  }, [selectedAgent]);

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await promptApi.list(selectedAgent || undefined, true);
      setPrompts(data.prompts);
    } catch (e) {
      message.error("加载失败");
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (values: any) => {
    try {
      await promptApi.create({
        agent_name: values.agent_name,
        template: values.template,
        version: values.version,
        description: values.description,
        variables: values.variables?.split(",").map((v: string) => v.trim()) || [],
      });
      message.success("Prompt 创建成功");
      setModalVisible(false);
      form.resetFields();
      loadData();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || "创建失败");
    }
  };

  const handleEdit = async (prompt: any, values: any) => {
    try {
      await promptApi.update(prompt.id, {
        template: values.template,
        description: values.description,
      });
      message.success("更新成功");
      setEditModal(null);
      loadData();
    } catch (e) {
      message.error("更新失败");
    }
  };

  const handleRollback = async (prompt: any) => {
    Modal.confirm({
      title: "确认回滚",
      content: `确定要将 ${prompt.agent_name} 回滚到版本 ${prompt.version} 吗？`,
      onOk: async () => {
        try {
          await promptApi.rollback(prompt.id);
          message.success("回滚成功");
          loadData();
        } catch (e) {
          message.error("回滚失败");
        }
      },
    });
  };

  const handleDelete = async (promptId: string) => {
    Modal.confirm({
      title: "确认删除",
      content: "确定要删除此版本的 Prompt 吗？",
      onOk: async () => {
        try {
          await promptApi.remove(promptId);
          message.success("删除成功");
          loadData();
        } catch (e) {
          message.error("删除失败");
        }
      },
    });
  };

  const getCurrentTag = (isCurrent: number) => {
    if (isCurrent) {
      return <Tag color="green">当前版本</Tag>;
    }
    return <Tag>历史版本</Tag>;
  };

  // 按 agent_name 分组
  const groupedPrompts: Record<string, any[]> = {};
  prompts.forEach((p) => {
    if (!groupedPrompts[p.agent_name]) {
      groupedPrompts[p.agent_name] = [];
    }
    groupedPrompts[p.agent_name].push(p);
  });

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>Prompt 管理中心</h2>
        <Space>
          <Select
            placeholder="筛选 Agent"
            allowClear
            style={{ width: 180 }}
            value={selectedAgent || undefined}
            onChange={setSelectedAgent}
          >
            {PROMPT_AGENTS.map((a) => (
              <Option key={a.value} value={a.value}>
                {a.label}
              </Option>
            ))}
          </Select>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setModalVisible(true)}
          >
            创建新版本
          </Button>
        </Space>
      </div>

      {Object.keys(groupedPrompts).length === 0 ? (
        <Card style={{ textAlign: "center", padding: "40px" }}>
          <BulbOutlined style={{ fontSize: 48, color: "#d9d9d9" }} />
          <p style={{ color: "#999" }}>暂无 Prompt 模板，点击"创建新版本"开始</p>
        </Card>
      ) : (
        Object.entries(groupedPrompts).map(([agentName, agentPrompts]) => {
          const agentInfo = PROMPT_AGENTS.find((a) => a.value === agentName);
          const currentPrompt = agentPrompts.find((p) => p.is_current);

          return (
            <Card
              key={agentName}
              title={
                <Space>
                  <Tag color="blue">
                    {agentInfo?.label || agentName}
                  </Tag>
                  <span style={{ color: "#666", fontSize: 13 }}>
                    {agentPrompts.length} 个版本
                  </span>
                </Space>
              }
              style={{ marginBottom: 16 }}
            >
              {/* 当前版本 */}
              {currentPrompt && (
                <Card
                  size="small"
                  style={{
                    marginBottom: 16,
                    background: "#f6ffed",
                    borderColor: "#b7eb8f",
                  }}
                  title={
                    <Space>
                      <Tag color="green">当前版本</Tag>
                      <span>v{currentPrompt.version}</span>
                    </Space>
                  }
                  extra={
                    <Button
                      size="small"
                      icon={<EditOutlined />}
                      onClick={() => setEditModal(currentPrompt)}
                    >
                      编辑
                    </Button>
                  }
                >
                  <pre
                    style={{
                      background: "#fff",
                      padding: 12,
                      borderRadius: 4,
                      maxHeight: 200,
                      overflow: "auto",
                      whiteSpace: "pre-wrap",
                      fontFamily: "monospace",
                      fontSize: 12,
                    }}
                  >
                    {currentPrompt.template}
                  </pre>
                  {currentPrompt.variables && (
                    <div style={{ marginTop: 8 }}>
                      <span style={{ color: "#666" }}>变量: </span>
                      {JSON.parse(currentPrompt.variables).map((v: string) => (
                        <Tag key={v} color="blue">
                          {"{"}
                          {v}
                          {"}"}
                        </Tag>
                      ))}
                    </div>
                  )}
                </Card>
              )}

              {/* 历史版本时间线 */}
              <details>
                <summary
                  style={{
                    cursor: "pointer",
                    color: "#1677ff",
                    marginBottom: 8,
                  }}
                >
                  <HistoryOutlined /> 查看历史版本 ({agentPrompts.filter((p) => !p.is_current).length})
                </summary>
                <Timeline
                  items={agentPrompts
                    .filter((p) => !p.is_current)
                    .sort((a, b) => new Date(b.created_time).getTime() - new Date(a.created_time).getTime())
                    .map((p) => ({
                      children: (
                        <div
                          style={{
                            padding: 8,
                            background: "#fafafa",
                            borderRadius: 4,
                          }}
                        >
                          <Space>
                            <Tag>v{p.version}</Tag>
                            <span style={{ color: "#999", fontSize: 12 }}>
                              {new Date(p.created_time).toLocaleString("zh-CN")}
                            </span>
                            <Button
                              size="small"
                              icon={<RollbackOutlined />}
                              onClick={() => handleRollback(p)}
                            >
                              回滚
                            </Button>
                            <Button
                              size="small"
                              danger
                              icon={<DeleteOutlined />}
                              onClick={() => handleDelete(p.id)}
                            >
                              删除
                            </Button>
                          </Space>
                          <div
                            style={{
                              marginTop: 4,
                              fontSize: 12,
                              color: "#666",
                              maxHeight: 60,
                              overflow: "hidden",
                            }}
                          >
                            {p.template?.substring(0, 100)}...
                          </div>
                        </div>
                      ),
                    }))}
                />
              </details>
            </Card>
          );
        })
      )}

      {/* 创建 Prompt 弹窗 */}
      <Modal
        title="创建新版本 Prompt"
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form form={form} onFinish={handleCreate} layout="vertical" initialValues={{ version: 'v1' }}>
          <Form.Item name="agent_name" label="目标 Agent" rules={[{ required: true }]}>
            <Select placeholder="选择 Agent">
              {PROMPT_AGENTS.map((a) => (
                <Option key={a.value} value={a.value}>
                  {a.label}
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="version" label="版本号" rules={[{ required: true }]}>
            <Input placeholder="例如: v2, v3" />
          </Form.Item>
          <Form.Item name="template" label="Prompt 模板" rules={[{ required: true }]}>
            <TextArea
              rows={6}
              placeholder="使用 {variable_name} 表示变量"
            />
          </Form.Item>
          <Form.Item name="variables" label="变量列表 (逗号分隔)">
            <Input placeholder="product, target_audience" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input placeholder="模板描述" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              创建版本
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* 编辑 Prompt 弹窗 */}
      <Modal
        title="编辑 Prompt"
        open={!!editModal}
        onCancel={() => setEditModal(null)}
        footer={null}
        width={600}
      >
        {editModal && (
          <Form
            initialValues={{
              template: editModal.template,
              description: editModal.description,
            }}
            onFinish={(values) => handleEdit(editModal, values)}
            layout="vertical"
          >
            <Form.Item name="template" label="Prompt 模板" rules={[{ required: true }]}>
              <TextArea rows={6} />
            </Form.Item>
            <Form.Item name="description" label="描述">
              <Input />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" block>
                保存
              </Button>
            </Form.Item>
          </Form>
        )}
      </Modal>
    </div>
  );
};

export default PromptManagementPage;
