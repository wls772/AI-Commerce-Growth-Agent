import React, { useState, useEffect } from "react";
import { Card, Table, Tag, Button, Space, Modal, Form, Input, Select, message, Progress } from "antd";
import { PlayCircleOutlined, CheckCircleOutlined, ExclamationCircleOutlined, ThunderboltOutlined } from "@ant-design/icons";
import { dashboardApi } from "../api/dashboardApi";

const { TextArea } = Input;
const { Option } = Select;

const GrowthPlansPage: React.FC = () => {
  const [plans, setPlans] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState<any>(null);
  const [generateModal, setGenerateModal] = useState(false);
  const [approveModal, setApproveModal] = useState<any>(null);
  const [generateForm] = Form.useForm();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [plansData, tasksData] = await Promise.all([
        dashboardApi.getPlans(),
        dashboardApi.getAgentTasks(),
      ]);
      setPlans(plansData.plans);
      setTasks(tasksData.tasks);
    } catch (e) {
      message.error("加载数据失败");
    } finally {
      setLoading(false);
    }
  };

  const handleGeneratePlan = async (values: any) => {
    try {
      const result = await dashboardApi.generatePlan({
        trigger_query: values.trigger_query,
        trigger_source: values.trigger_source || "manual",
        insight_type: values.insight_type,
      });
      message.success("增长计划生成成功");
      setGenerateModal(false);
      generateForm.resetFields();
      loadData();
    } catch (e) {
      message.error("生成计划失败");
    }
  };

  const handleExecutePlan = async (planId: string) => {
    try {
      const result = await dashboardApi.executePlan(planId);
      message.success(`执行完成: ${result.completed_count}成功, ${result.failed_count}失败`);
      loadData();
    } catch (e) {
      message.error("执行失败");
    }
  };

  const handleEvaluatePlan = async (planId: string) => {
    try {
      const result = await dashboardApi.evaluatePlan(planId);
      message.success(`评估完成: 效果评分 ${result.effect_score}`);
      loadData();
    } catch (e) {
      message.error("评估失败");
    }
  };

  const handleApproveTask = async (taskId: string, approver: string, decision: string) => {
    try {
      await dashboardApi.approveTask(taskId, approver, decision, "审批通过");
      message.success("审批完成");
      setApproveModal(null);
      loadData();
    } catch (e) {
      message.error("审批失败");
    }
  };

  const getStatusTag = (status: string) => {
    const map: Record<string, { color: string; text: string }> = {
      pending: { color: "default", text: "待执行" },
      approved: { color: "blue", text: "已审批" },
      executing: { color: "processing", text: "执行中" },
      completed: { color: "success", text: "已完成" },
      failed: { color: "error", text: "失败" },
    };
    const config = map[status] || { color: "default", text: status };
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  const getPriorityTag = (priority: string) => {
    const map: Record<string, { color: string; text: string }> = {
      high: { color: "red", text: "高" },
      medium: { color: "orange", text: "中" },
      low: { color: "green", text: "低" },
    };
    const config = map[priority] || { color: "default", text: priority };
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  return (
    <div style={{ padding: "0 0 24px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>AI 任务中心</h2>
        <Button
          type="primary"
          icon={<ThunderboltOutlined />}
          onClick={() => setGenerateModal(true)}
        >
          生成增长计划
        </Button>
      </div>

      <Card title="增长计划" style={{ marginBottom: 16 }} loading={loading}>
        <Table
          dataSource={plans}
          rowKey="id"
          pagination={{ pageSize: 5 }}
          columns={[
            { title: "计划目标", dataIndex: "goal", key: "goal" },
            { title: "触发来源", dataIndex: "trigger_source", key: "trigger_source", render: (v) => <Tag>{v}</Tag> },
            { title: "状态", dataIndex: "status", key: "status", render: getStatusTag },
            { title: "进度", dataIndex: "progress", key: "progress", render: (v) => <Progress percent={Math.round(v || 0)} size="small" /> },
            { title: "需审批", dataIndex: "approval_required", key: "approval_required", render: (v) => v ? <Tag color="orange">是</Tag> : <Tag color="green">否</Tag> },
            {
              title: "操作",
              key: "action",
              render: (_: any, record: any) => (
                <Space>
                  <Button size="small" icon={<PlayCircleOutlined />} onClick={() => handleExecutePlan(record.id)}>
                    执行
                  </Button>
                  <Button size="small" onClick={() => handleEvaluatePlan(record.id)}>
                    评估
                  </Button>
                  <Button size="small" onClick={() => setSelectedPlan(record)}>
                    详情
                  </Button>
                </Space>
              ),
            },
          ]}
        />
      </Card>

      <Card title="Agent 任务" loading={loading}>
        <Table
          dataSource={tasks}
          rowKey="id"
          pagination={{ pageSize: 8 }}
          columns={[
            { title: "任务名", dataIndex: "task_name", key: "task_name" },
            { title: "执行Agent", dataIndex: "agent_name", key: "agent_name", render: (v) => <Tag color="blue">{v}</Tag> },
            { title: "优先级", dataIndex: "priority", key: "priority", render: getPriorityTag },
            { title: "状态", dataIndex: "status", key: "status", render: getStatusTag },
            { title: "需审批", dataIndex: "approval_required", key: "approval_required", render: (v) => v ? <Tag color="orange">是</Tag> : <Tag color="green">否</Tag> },
            {
              title: "操作",
              key: "action",
              render: (_: any, record: any) =>
                record.approval_required && record.status === "pending" ? (
                  <Button
                    size="small"
                    type="primary"
                    icon={<CheckCircleOutlined />}
                    onClick={() => setApproveModal(record)}
                  >
                    审批
                  </Button>
                ) : null,
            },
          ]}
        />
      </Card>

      <Modal
        title="生成增长计划"
        open={generateModal}
        onCancel={() => setGenerateModal(false)}
        footer={null}
      >
        <Form form={generateForm} onFinish={handleGeneratePlan} layout="vertical" initialValues={{ trigger_source: 'manual' }}>
          <Form.Item name="trigger_query" label="问题描述" rules={[{ required: true }]}>
            <TextArea rows={3} placeholder="例如: 最近销量下降怎么办" />
          </Form.Item>
          <Form.Item name="insight_type" label="问题类型">
            <Select placeholder="选择问题类型">
              <Option value="sales">销售问题</Option>
              <Option value="advertising">广告问题</Option>
              <Option value="competitor">竞品威胁</Option>
              <Option value="user">用户问题</Option>
              <Option value="content">内容问题</Option>
            </Select>
          </Form.Item>
          <Form.Item name="trigger_source" label="触发来源">
            <Select>
              <Option value="manual">手动</Option>
              <Option value="insight">Insight触发</Option>
              <Option value="alert">告警触发</Option>
            </Select>
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              生成计划
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="审批任务"
        open={!!approveModal}
        onCancel={() => setApproveModal(null)}
        footer={null}
      >
        {approveModal && (
          <div>
            <p><strong>任务:</strong> {approveModal.task_name}</p>
            <p><strong>Agent:</strong> {approveModal.agent_name}</p>
            <p><strong>风险等级:</strong> <Tag color="red">高</Tag></p>
            <Space style={{ marginTop: 16 }}>
              <Button
                type="primary"
                icon={<CheckCircleOutlined />}
                onClick={() => handleApproveTask(approveModal.id, "运营经理", "approved")}
              >
                批准
              </Button>
              <Button
                danger
                icon={<ExclamationCircleOutlined />}
                onClick={() => handleApproveTask(approveModal.id, "运营经理", "rejected")}
              >
                拒绝
              </Button>
            </Space>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default GrowthPlansPage;
