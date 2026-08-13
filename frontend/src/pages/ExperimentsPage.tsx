import React, { useState, useEffect } from "react";
import { Card, Table, Tag, Button, Space, Modal, Form, Input, Select, message, Statistic, Row } from "antd";
import { PlusOutlined, ExperimentOutlined, TrophyOutlined } from "@ant-design/icons";
import { dashboardApi } from "../api/dashboardApi";

const { Option } = Select;

const ExperimentsPage: React.FC = () => {
  const [experiments, setExperiments] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [createModal, setCreateModal] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await dashboardApi.getExperiments();
      setExperiments(data.experiments);
    } catch (e) {
      message.error("加载实验失败");
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (values: any) => {
    try {
      await dashboardApi.createExperiment({
        experiment_name: values.experiment_name,
        hypothesis: values.hypothesis,
        strategy: values.strategy,
        metrics: values.metrics?.split(",").map((m: string) => m.trim()) || [],
        variant_a: { name: "A", content: values.variant_a },
        variant_b: { name: "B", content: values.variant_b },
      });
      message.success("实验创建成功");
      setCreateModal(false);
      form.resetFields();
      loadData();
    } catch (e) {
      message.error("创建实验失败");
    }
  };

  const getStatusTag = (status: string) => {
    const map: Record<string, { color: string; text: string }> = {
      draft: { color: "default", text: "草稿" },
      running: { color: "processing", text: "进行中" },
      completed: { color: "success", text: "已完成" },
    };
    const config = map[status] || { color: "default", text: status };
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  const completedCount = experiments.filter((e) => e.status === "completed").length;
  const runningCount = experiments.filter((e) => e.status === "running").length;

  return (
    <div style={{ padding: "0 0 24px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>增长实验</h2>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateModal(true)}>
          创建实验
        </Button>
      </div>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Card>
          <Statistic title="总实验数" value={experiments.length} prefix={<ExperimentOutlined />} />
        </Card>
        <Card>
          <Statistic title="进行中" value={runningCount} valueStyle={{ color: "#1890ff" }} />
        </Card>
        <Card>
          <Statistic title="已完成" value={completedCount} valueStyle={{ color: "#52c41a" }} prefix={<TrophyOutlined />} />
        </Card>
      </Row>

      <Card loading={loading}>
        <Table
          dataSource={experiments}
          rowKey="id"
          pagination={{ pageSize: 10 }}
          columns={[
            { title: "实验名称", dataIndex: "experiment_name", key: "experiment_name" },
            { title: "假设", dataIndex: "hypothesis", key: "hypothesis", ellipsis: true },
            { title: "状态", dataIndex: "status", key: "status", render: getStatusTag },
            { title: "胜出版本", dataIndex: "winner", key: "winner", render: (v) => v ? <Tag color="gold">{v}</Tag> : "-" },
            { title: "置信度", dataIndex: "confidence", key: "confidence", render: (v) => v > 0 ? `${v}%` : "-" },
            { title: "创建时间", dataIndex: "created_time", key: "created_time", render: (v) => v ? new Date(v).toLocaleString("zh-CN") : "-" },
          ]}
        />
      </Card>

      <Modal title="创建增长实验" open={createModal} onCancel={() => setCreateModal(false)} footer={null}>
        <Form form={form} onFinish={handleCreate} layout="vertical">
          <Form.Item name="experiment_name" label="实验名称" rules={[{ required: true }]}>
            <Input placeholder="例如: 新标题A/B测试" />
          </Form.Item>
          <Form.Item name="hypothesis" label="假设" rules={[{ required: true }]}>
            <Input.TextArea rows={2} placeholder="例如: AI优化标题能提升CTR 15%" />
          </Form.Item>
          <Form.Item name="metrics" label="衡量指标" tooltip="用逗号分隔">
            <Input placeholder="CTR, CVR, GMV" />
          </Form.Item>
          <Form.Item name="variant_a" label="A版本(对照组)" rules={[{ required: true }]}>
            <Input placeholder="例如: 原标题" />
          </Form.Item>
          <Form.Item name="variant_b" label="B版本(实验组)" rules={[{ required: true }]}>
            <Input placeholder="例如: AI优化标题" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              创建实验
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default ExperimentsPage;
