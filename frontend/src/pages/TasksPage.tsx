import React, { useEffect, useState } from "react";
import {
  Card,
  Table,
  Tag,
  Button,
  Space,
  Select,
  Dropdown,
  Badge,
  message,
  Progress,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import { DownOutlined } from "@ant-design/icons";
import { dashboardApi } from "../api/dashboardApi";
import type { StrategyTask } from "../api/dashboardApi";

const TasksPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [tasks, setTasks] = useState<StrategyTask[]>([]);
  const [filterStatus, setFilterStatus] = useState<string | undefined>();
  const [filterPriority, setFilterPriority] = useState<string | undefined>();

  useEffect(() => {
    loadTasks();
  }, [filterStatus, filterPriority]);

  const loadTasks = async () => {
    try {
      setLoading(true);
      const data = await dashboardApi.getTasks(filterStatus, filterPriority, 100);
      setTasks(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleStatusChange = async (taskId: string, newStatus: string) => {
    try {
      await dashboardApi.updateTask(taskId, newStatus);
      message.success(`任务已更新为「${newStatus}」`);
      loadTasks();
    } catch (e) {
      message.error("更新失败");
    }
  };

  const priorityTag = (p: string) => {
    const map: Record<string, { color: string; label: string }> = {
      high: { color: "red", label: "高优先级" },
      medium: { color: "orange", label: "中优先级" },
      low: { color: "blue", label: "低优先级" },
    };
    const cfg = map[p] || map.medium;
    return <Tag color={cfg.color}>{cfg.label}</Tag>;
  };

  const statusTag = (s: string) => {
    const map: Record<string, { color: string; label: string }> = {
      pending: { color: "default", label: "待执行" },
      in_progress: { color: "processing", label: "执行中" },
      completed: { color: "success", label: "已完成" },
      cancelled: { color: "warning", label: "已取消" },
    };
    const cfg = map[s] || map.pending;
    return <Badge status={cfg.color as any} text={cfg.label} />;
  };

  const columns: ColumnsType<StrategyTask> = [
    {
      title: "优先级",
      dataIndex: "priority",
      key: "priority",
      width: 110,
      render: (p: string) => priorityTag(p),
    },
    {
      title: "任务标题",
      dataIndex: "title",
      key: "title",
      width: 220,
      render: (text: string) => <span style={{ fontWeight: 500 }}>{text}</span>,
    },
    {
      title: "描述",
      dataIndex: "description",
      key: "description",
      ellipsis: true,
      render: (text: string) => <span style={{ color: "#8c8c8c" }}>{text || "-"}</span>,
    },
    {
      title: "行动步骤",
      dataIndex: "action_steps",
      key: "action_steps",
      width: 250,
      render: (steps: string[]) =>
        steps && steps.length > 0 ? (
          <Space direction="vertical" size={2}>
            {steps.slice(0, 2).map((s, i) => (
              <span key={i} style={{ fontSize: 12, color: "#595959" }}>
                • {s}
              </span>
            ))}
            {steps.length > 2 && (
              <span style={{ fontSize: 12, color: "#bfbfbf" }}>
                +{steps.length - 2} 更多步骤
              </span>
            )}
          </Space>
        ) : (
          <span style={{ color: "#bfbfbf" }}>-</span>
        ),
    },
    {
      title: "来源 Agent",
      dataIndex: "agent_name",
      key: "agent_name",
      width: 130,
      render: (name: string) => (
        <Tag color="purple">{name || "insight_agent"}</Tag>
      ),
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 110,
      render: (s: string) => statusTag(s),
    },
    {
      title: "更新时间",
      dataIndex: "updated_time",
      key: "updated_time",
      width: 170,
      render: (t: string) => (
        <span style={{ color: "#8c8c8c", fontSize: 12 }}>
          {t ? new Date(t).toLocaleString("zh-CN") : "-"}
        </span>
      ),
    },
    {
      title: "操作",
      key: "actions",
      width: 150,
      fixed: "right",
      render: (_, record) => (
        <Dropdown
          menu={{
            items: [
              {
                key: "start",
                label: "开始执行",
                disabled: record.status !== "pending",
                onClick: () => handleStatusChange(record.id, "in_progress"),
              },
              {
                key: "complete",
                label: "标记完成",
                disabled: record.status === "completed",
                onClick: () => handleStatusChange(record.id, "completed"),
              },
              {
                key: "cancel",
                label: "取消任务",
                disabled: record.status === "completed" || record.status === "cancelled",
                onClick: () => handleStatusChange(record.id, "cancelled"),
              },
            ],
          }}
        >
          <Button size="small">
            操作 <DownOutlined />
          </Button>
        </Dropdown>
      ),
    },
  ];

  const pendingCount = tasks.filter((t) => t.status === "pending").length;
  const inProgressCount = tasks.filter((t) => t.status === "in_progress").length;
  const completedCount = tasks.filter((t) => t.status === "completed").length;

  return (
    <div style={{ padding: "0 0 24px" }}>
      {/* 统计 */}
      <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
        <Card
          style={{
            flex: 1,
            borderRadius: 12,
            borderLeft: "4px solid #faad14",
          }}
        >
          <Progress
            type="dashboard"
            percent={pendingCount}
            size={80}
            strokeColor="#faad14"
            format={(p) => `${p}`}
          />
          <div style={{ textAlign: "center", marginTop: 8 }}>
            <span style={{ color: "#8c8c8c" }}>待执行</span>
          </div>
        </Card>
        <Card
          style={{
            flex: 1,
            borderRadius: 12,
            borderLeft: "4px solid #1677ff",
          }}
        >
          <Progress
            type="dashboard"
            percent={inProgressCount}
            size={80}
            strokeColor="#1677ff"
            format={(p) => `${p}`}
          />
          <div style={{ textAlign: "center", marginTop: 8 }}>
            <span style={{ color: "#8c8c8c" }}>执行中</span>
          </div>
        </Card>
        <Card
          style={{
            flex: 1,
            borderRadius: 12,
            borderLeft: "4px solid #52c41a",
          }}
        >
          <Progress
            type="dashboard"
            percent={completedCount}
            size={80}
            strokeColor="#52c41a"
            format={(p) => `${p}`}
          />
          <div style={{ textAlign: "center", marginTop: 8 }}>
            <span style={{ color: "#8c8c8c" }}>已完成</span>
          </div>
        </Card>
      </div>

      <Card
        title="策略任务列表"
        style={{ borderRadius: 12 }}
        extra={
          <Space>
            <Select
              placeholder="状态"
              allowClear
              style={{ width: 120 }}
              value={filterStatus}
              onChange={setFilterStatus}
              options={[
                { value: "pending", label: "待执行" },
                { value: "in_progress", label: "执行中" },
                { value: "completed", label: "已完成" },
              ]}
            />
            <Select
              placeholder="优先级"
              allowClear
              style={{ width: 120 }}
              value={filterPriority}
              onChange={setFilterPriority}
              options={[
                { value: "high", label: "高优先级" },
                { value: "medium", label: "中优先级" },
                { value: "low", label: "低优先级" },
              ]}
            />
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={tasks}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 15, showSizeChanger: true }}
          scroll={{ x: 1200 }}
        />
      </Card>
    </div>
  );
};

export default TasksPage;