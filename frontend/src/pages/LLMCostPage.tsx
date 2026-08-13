import React, { useState, useEffect } from "react";
import { Card, Table, Tag, Row, Col, Statistic, Select, DatePicker, Space } from "antd";
import { DollarOutlined, WalletOutlined, ExperimentOutlined, RiseOutlined } from "@ant-design/icons";
import { llmApi } from "../api/enterpriseApi";

const { Option } = Select;
const { RangePicker } = DatePicker;

const LLMCostPage: React.FC = () => {
  const [summary, setSummary] = useState<any>(null);
  const [records, setRecords] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedModel, setSelectedModel] = useState<string>("");

  useEffect(() => {
    loadData();
  }, [selectedModel]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [summaryData, recordsData] = await Promise.all([
        llmApi.getSummary(),
        llmApi.list({ model_name: selectedModel, limit: 100 }),
      ]);
      setSummary(summaryData);
      setRecords(recordsData.records);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>LLM 成本中心</h2>
        <Space>
          <RangePicker />
          <Select
            placeholder="模型筛选"
            allowClear
            style={{ width: 150 }}
            value={selectedModel || undefined}
            onChange={setSelectedModel}
          >
            {summary?.by_model?.map((m: any) => (
              <Option key={m.model_name} value={m.model_name}>
                {m.model_name}
              </Option>
            ))}
          </Select>
        </Space>
      </div>

      {/* 汇总统计 */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="总费用 (USD)"
              value={summary?.totals?.total_cost_usd || 0}
              precision={4}
              prefix={<DollarOutlined />}
              valueStyle={{ color: "#eb2f96", fontSize: 24 }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="总 Token"
              value={summary?.totals?.total_tokens || 0}
              prefix={<WalletOutlined />}
              valueStyle={{ color: "#1677ff" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="总请求数"
              value={summary?.totals?.total_requests || 0}
              prefix={<ExperimentOutlined />}
              valueStyle={{ color: "#52c41a" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="平均Token/请求"
              value={
                summary?.totals?.total_requests
                  ? Math.round(summary.totals.total_tokens / summary.totals.total_requests)
                  : 0
              }
              prefix={<RiseOutlined />}
              valueStyle={{ color: "#faad14" }}
            />
          </Card>
        </Col>
      </Row>

      {/* 按模型统计 */}
      {summary?.by_model?.length > 0 && (
        <Card title="按模型统计" style={{ marginBottom: 24 }}>
          <Row gutter={[16, 16]}>
            {summary.by_model.map((m: any) => (
              <Col span={8} key={m.model_name}>
                <Card
                  size="small"
                  style={{ background: "#f6f8fa" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <Tag color="purple">{m.model_name}</Tag>
                    <span style={{ color: "#999", fontSize: 12 }}>
                      {m.request_count} 次调用
                    </span>
                  </div>
                  <div style={{ marginTop: 8 }}>
                    <span style={{ color: "#eb2f96", fontSize: 18, fontWeight: 600 }}>
                      ${m.total_cost?.toFixed(4) || "0"}
                    </span>
                    <span style={{ color: "#666", marginLeft: 8 }}>
                      {(m.total_input_tokens?.toLocaleString() || 0)} input + {(m.total_output_tokens?.toLocaleString() || 0)} output
                    </span>
                  </div>
                </Card>
              </Col>
            ))}
          </Row>
        </Card>
      )}

      {/* 详细记录 */}
      <Card title="使用明细" loading={loading}>
        <Table
          dataSource={records}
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
              title: "模型",
              dataIndex: "model_name",
              key: "model_name",
              render: (v: string) => <Tag color="purple">{v}</Tag>,
              width: 140,
            },
            {
              title: "Agent",
              dataIndex: "agent_name",
              key: "agent_name",
              render: (v: string) => v ? <Tag color="blue">{v}</Tag> : "-",
              width: 120,
            },
            {
              title: "Input",
              dataIndex: "input_tokens",
              key: "input_tokens",
              render: (v: number) => v?.toLocaleString() || 0,
              width: 100,
            },
            {
              title: "Output",
              dataIndex: "output_tokens",
              key: "output_tokens",
              render: (v: number) => v?.toLocaleString() || 0,
              width: 100,
            },
            {
              title: "费用 (USD)",
              dataIndex: "cost_usd",
              key: "cost_usd",
              render: (v: number) => (
                <span style={{ color: "#eb2f96", fontWeight: 500 }}>${v?.toFixed(4) || "0"}</span>
              ),
              width: 120,
            },
            {
              title: "耗时(ms)",
              dataIndex: "latency_ms",
              key: "latency_ms",
              width: 100,
            },
            {
              title: "状态",
              dataIndex: "status",
              key: "status",
              render: (v: string) => (
                <Tag color={v === "success" ? "green" : "red"}>{v}</Tag>
              ),
              width: 80,
            },
          ]}
        />
      </Card>
    </div>
  );
};

export default LLMCostPage;
