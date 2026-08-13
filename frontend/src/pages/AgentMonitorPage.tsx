import React, { useState, useEffect } from "react";
import { Card, Table, Tag, Row, Col, Statistic, DatePicker, Space, Progress } from "antd";
import { ThunderboltOutlined, CheckCircleFilled, CloseCircleFilled, ClockCircleOutlined, DollarOutlined } from "@ant-design/icons";
import { traceApi } from "../api/enterpriseApi";

const { RangePicker } = DatePicker;

const AgentMonitorPage: React.FC = () => {
  const [stats, setStats] = useState<any>(null);
  const [traces, setTraces] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [statsData, tracesData] = await Promise.all([
        traceApi.getStats(),
        traceApi.list({ limit: 50 }),
      ]);
      setStats(statsData);
      setTraces(tracesData.traces);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const getStatusTag = (status: string) => {
    if (status === "success") return <Tag color="success">成功</Tag>;
    if (status === "failed") return <Tag color="error">失败</Tag>;
    return <Tag>{status}</Tag>;
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>Agent 监控中心</h2>
        <Space>
          <span>时间范围:</span>
          <RangePicker />
        </Space>
      </div>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="总调用次数"
              value={stats?.summary?.total_traces || 0}
              prefix={<ThunderboltOutlined />}
              valueStyle={{ color: "#1677ff" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="成功率"
              value={stats?.summary?.success_rate || 0}
              precision={1}
              suffix="%"
              prefix={<CheckCircleFilled />}
              valueStyle={{ color: "#52c41a" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="平均耗时"
              value={stats?.summary?.avg_latency_ms || 0}
              suffix="ms"
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: "#faad14" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="总Token消耗"
              value={stats?.summary?.total_tokens || 0}
              prefix={<DollarOutlined />}
              valueStyle={{ color: "#eb2f96" }}
            />
          </Card>
        </Col>
      </Row>

      {/* Agent 统计表格 */}
      {stats?.by_agent?.length > 0 && (
        <Card title="各 Agent 统计" style={{ marginBottom: 24 }}>
          <Table
            dataSource={stats.by_agent}
            rowKey="agent_name"
            pagination={false}
            columns={[
              {
                title: "Agent",
                dataIndex: "agent_name",
                key: "agent_name",
                render: (v: string) => <Tag color="blue">{v}</Tag>,
              },
              { title: "调用次数", dataIndex: "total", key: "total" },
              {
                title: "成功率",
                dataIndex: "success_rate",
                key: "success_rate",
                render: (v: number) => (
                  <Progress
                    percent={v}
                    size="small"
                    status={v >= 90 ? "success" : v >= 70 ? "normal" : "exception"}
                  />
                ),
              },
              {
                title: "平均耗时(ms)",
                dataIndex: "avg_latency_ms",
                key: "avg_latency_ms",
              },
              {
                title: "Token消耗",
                dataIndex: "total_tokens",
                key: "total_tokens",
              },
            ]}
          />
        </Card>
      )}

      {/* 最新 Trace 列表 */}
      <Card title="最新 Agent 执行记录" loading={loading}>
        <Table
          dataSource={traces}
          rowKey="id"
          pagination={{ pageSize: 10 }}
          columns={[
            {
              title: "时间",
              dataIndex: "created_time",
              key: "created_time",
              render: (v: string) => (v ? new Date(v).toLocaleString("zh-CN") : "-"),
              width: 160,
            },
            {
              title: "Agent",
              dataIndex: "agent_name",
              key: "agent_name",
              render: (v: string) => <Tag color="blue">{v}</Tag>,
              width: 120,
            },
            {
              title: "状态",
              dataIndex: "status",
              key: "status",
              render: getStatusTag,
              width: 80,
            },
            {
              title: "输入",
              dataIndex: "input_text",
              key: "input_text",
              ellipsis: true,
            },
            {
              title: "耗时(ms)",
              dataIndex: "latency_ms",
              key: "latency_ms",
              width: 100,
            },
            {
              title: "Token",
              dataIndex: "total_tokens",
              key: "total_tokens",
              width: 100,
            },
          ]}
        />
      </Card>
    </div>
  );
};

export default AgentMonitorPage;
