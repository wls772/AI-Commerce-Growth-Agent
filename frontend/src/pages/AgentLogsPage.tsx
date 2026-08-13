import React, { useEffect, useState } from "react";
import {
  Card,
  Table,
  Tag,
  Select,
  Space,
  Progress,
  Statistic,
  Row,
  Col,
  Badge,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import { dashboardApi } from "../api/dashboardApi";
import type { AgentLog, AgentStats } from "../api/dashboardApi";

const AgentLogsPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [stats, setStats] = useState<AgentStats | null>(null);
  const [filterAgent, setFilterAgent] = useState<string | undefined>();

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 15000);
    return () => clearInterval(timer);
  }, [filterAgent]);

  const loadData = async () => {
    try {
      setLoading(true);
      const data = await dashboardApi.getAgentLogs(filterAgent, undefined, 24, 100);
      setLogs(data.logs);
      setStats(data.stats);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const agentOptions = Array.from(new Set(logs.map((l) => l.agent_name))).map((a) => ({
    value: a,
    label: a,
  }));

  const statusColor = (status: string) => {
    if (status === "success") return "success";
    if (status === "failed") return "error";
    return "default";
  };

  const columns: ColumnsType<AgentLog> = [
    {
      title: "Agent",
      dataIndex: "agent_name",
      key: "agent_name",
      width: 140,
      render: (name: string) => (
        <Tag color="blue" style={{ fontWeight: 500 }}>
          {name}
        </Tag>
      ),
    },
    {
      title: "任务",
      dataIndex: "task",
      key: "task",
      ellipsis: true,
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 90,
      render: (status: string) => (
        <Badge status={statusColor(status) as any} text={status} />
      ),
    },
    {
      title: "耗时",
      dataIndex: "duration_ms",
      key: "duration_ms",
      width: 100,
      render: (ms: number) => (
        <span style={{ color: ms > 3000 ? "#faad14" : "#595959" }}>
          {ms >= 1000 ? `${(ms / 1000).toFixed(2)}s` : `${ms}ms`}
        </span>
      ),
    },
    {
      title: "摘要",
      dataIndex: "output_summary",
      key: "output_summary",
      ellipsis: true,
      render: (text: string) => <span style={{ color: "#8c8c8c" }}>{text || "-"}</span>,
    },
    {
      title: "时间",
      dataIndex: "created_time",
      key: "created_time",
      width: 170,
      render: (t: string) => (
        <span style={{ color: "#8c8c8c", fontSize: 12 }}>
          {new Date(t).toLocaleString("zh-CN")}
        </span>
      ),
    },
  ];

  return (
    <div style={{ padding: "0 0 24px" }}>
      {/* 统计卡片 */}
      {stats && (
        <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
          <Col span={6}>
            <Card style={{ borderRadius: 12 }}>
              <Statistic title="总执行次数" value={stats.total_executions} />
            </Card>
          </Col>
          <Col span={6}>
            <Card style={{ borderRadius: 12 }}>
              <Statistic
                title="成功率"
                value={stats.success_rate}
                suffix="%"
                valueStyle={{ color: "#52c41a" }}
              />
              <Progress
                percent={Math.round(stats.success_rate)}
                showInfo={false}
                strokeColor="#52c41a"
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card style={{ borderRadius: 12 }}>
              <Statistic
                title="平均耗时"
                value={stats.avg_duration_ms}
                suffix="ms"
                valueStyle={{ color: "#1677ff" }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card style={{ borderRadius: 12 }}>
              <Statistic
                title="失败次数"
                value={stats.failed_count}
                valueStyle={{ color: stats.failed_count > 0 ? "#ff4d4f" : "#595959" }}
              />
            </Card>
          </Col>
        </Row>
      )}

      {/* 按 Agent 分布 */}
      {stats?.by_agent && Object.keys(stats.by_agent).length > 0 && (
        <Card
          title="各 Agent 执行分布"
          style={{ borderRadius: 12, marginBottom: 16 }}
        >
          <Row gutter={[16, 16]}>
            {Object.entries(stats.by_agent).map(([agent, counts]) => {
              const total = counts.success + counts.failed;
              const rate = total > 0 ? Math.round((counts.success / total) * 100) : 0;
              return (
                <Col xs={24} sm={12} md={8} lg={6} key={agent}>
                  <Card size="small" style={{ borderRadius: 8 }}>
                    <div style={{ fontWeight: 500, marginBottom: 8 }}>
                      <Tag color="blue">{agent}</Tag>
                    </div>
                    <div style={{ fontSize: 20, fontWeight: 600, marginBottom: 4 }}>
                      {total} 次
                    </div>
                    <Progress
                      percent={rate}
                      size="small"
                      strokeColor={rate >= 90 ? "#52c41a" : rate >= 70 ? "#faad14" : "#ff4d4f"}
                      format={(p) => `成功率 ${p}%`}
                    />
                  </Card>
                </Col>
              );
            })}
          </Row>
        </Card>
      )}

      {/* 日志表格 */}
      <Card
        title="Agent 执行日志"
        style={{ borderRadius: 12 }}
        extra={
          <Space>
            <Select
              placeholder="过滤 Agent"
              allowClear
              style={{ width: 160 }}
              value={filterAgent}
              onChange={(v) => setFilterAgent(v)}
              options={agentOptions}
            />
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={logs}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 20, showSizeChanger: true }}
        />
      </Card>
    </div>
  );
};

export default AgentLogsPage;