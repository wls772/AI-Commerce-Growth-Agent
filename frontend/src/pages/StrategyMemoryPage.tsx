import React, { useState, useEffect } from "react";
import { Card, Table, Tag, Input, Select, Row, Col, Empty } from "antd";
import { SearchOutlined, BulbOutlined, CheckCircleFilled, CloseCircleFilled } from "@ant-design/icons";
import { dashboardApi } from "../api/dashboardApi";

const { Option } = Select;

const StrategyMemoryPage: React.FC = () => {
  const [memories, setMemories] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [outcomeFilter, setOutcomeFilter] = useState<string | undefined>();

  useEffect(() => {
    loadData();
  }, [outcomeFilter]);

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await dashboardApi.getStrategyMemory(undefined, undefined, outcomeFilter);
      setMemories(data.memories);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    loadData();
  };

  const successCount = memories.filter((m) => m.outcome === "success").length;
  const failureCount = memories.filter((m) => m.outcome === "failure").length;

  const getOutcomeTag = (outcome: string) => {
    if (outcome === "success") return <Tag color="success">成功</Tag>;
    if (outcome === "failure") return <Tag color="error">失败</Tag>;
    return <Tag>{outcome}</Tag>;
  };

  return (
    <div style={{ padding: "0 0 24px" }}>
      <h2 style={{ margin: "0 0 16px 0" }}>策略记忆库</h2>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={8}>
          <Card>
            <div style={{ textAlign: "center" }}>
              <BulbOutlined style={{ fontSize: 32, color: "#faad14" }} />
              <div style={{ fontSize: 24, fontWeight: 600, marginTop: 8 }}>{memories.length}</div>
              <div style={{ color: "#999" }}>总经验数</div>
            </div>
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <div style={{ textAlign: "center" }}>
              <CheckCircleFilled style={{ fontSize: 32, color: "#52c41a" }} />
              <div style={{ fontSize: 24, fontWeight: 600, marginTop: 8, color: "#52c41a" }}>
                {successCount}
              </div>
              <div style={{ color: "#999" }}>成功案例</div>
            </div>
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <div style={{ textAlign: "center" }}>
              <CloseCircleFilled style={{ fontSize: 32, color: "#ff4d4f" }} />
              <div style={{ fontSize: 24, fontWeight: 600, marginTop: 8, color: "#ff4d4f" }}>
                {failureCount}
              </div>
              <div style={{ color: "#999" }}>失败教训</div>
            </div>
          </Card>
        </Col>
      </Row>

      <Card
        title="经验教训检索"
        extra={
          <div style={{ display: "flex", gap: 8 }}>
            <Input
              placeholder="搜索策略..."
              prefix={<SearchOutlined />}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onPressEnter={handleSearch}
              style={{ width: 200 }}
            />
            <Select
              placeholder="结果"
              allowClear
              style={{ width: 120 }}
              value={outcomeFilter}
              onChange={(v) => setOutcomeFilter(v)}
            >
              <Option value="success">成功</Option>
              <Option value="failure">失败</Option>
            </Select>
          </div>
        }
      >
        {memories.length === 0 ? (
          <Empty description="暂无策略记忆。执行增长计划后会自动积累经验。" />
        ) : (
          <Table
            dataSource={memories}
            rowKey="id"
            pagination={{ pageSize: 10 }}
            loading={loading}
            columns={[
              {
                title: "策略名称",
                dataIndex: "strategy_name",
                key: "strategy_name",
                render: (v) => <strong>{v}</strong>,
              },
              {
                title: "策略类型",
                dataIndex: "strategy_type",
                key: "strategy_type",
                render: (v) => <Tag color="blue">{v || "-"}</Tag>,
              },
              {
                title: "结果",
                dataIndex: "outcome",
                key: "outcome",
                render: getOutcomeTag,
              },
              {
                title: "效果评分",
                dataIndex: "effect_score",
                key: "effect_score",
                render: (v) => v > 0 ? <span style={{ color: v >= 80 ? "#52c41a" : v >= 60 ? "#faad14" : "#ff4d4f", fontWeight: 600 }}>{v}</span> : "-",
              },
              {
                title: "经验教训",
                dataIndex: "lessons_learned",
                key: "lessons_learned",
                render: (lessons: string[]) => (
                  <div>
                    {(lessons || []).slice(0, 2).map((l, i) => (
                      <div key={i} style={{ color: "#666", fontSize: 12 }}>• {l}</div>
                    ))}
                    {(lessons || []).length > 2 && (
                      <Tag>等{(lessons || []).length}条</Tag>
                    )}
                  </div>
                ),
              },
              {
                title: "创建时间",
                dataIndex: "created_time",
                key: "created_time",
                render: (v) => v ? new Date(v).toLocaleString("zh-CN") : "-",
              },
            ]}
          />
        )}
      </Card>
    </div>
  );
};

export default StrategyMemoryPage;
