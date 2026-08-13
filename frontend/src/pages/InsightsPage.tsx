import React, { useEffect, useState } from "react";
import {
  Card,
  Row,
  Col,
  Tag,
  Select,
  Button,
  Space,
  Empty,
  Statistic,
  Spin,
} from "antd";
import { ReloadOutlined } from "@ant-design/icons";
import InsightCard from "../components/InsightCard";
import { dashboardApi } from "../api/dashboardApi";
import type { Insight } from "../api/dashboardApi";

const InsightsPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [filterLevel, setFilterLevel] = useState<string | undefined>();
  const [filterType, setFilterType] = useState<string | undefined>();

  useEffect(() => {
    loadInsights();
  }, [filterLevel, filterType]);

  const loadInsights = async () => {
    try {
      setLoading(true);
      const data = await dashboardApi.getInsights(filterLevel, filterType, 50);
      setInsights(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyze = async () => {
    try {
      setLoading(true);
      await dashboardApi.triggerInsightAnalysis();
      loadInsights();
    } catch (e) {
      console.error(e);
    }
  };

  const criticalCount = insights.filter((i) => i.level === "critical").length;
  const warningCount = insights.filter((i) => i.level === "warning").length;
  const opportunityCount = insights.filter((i) => i.level === "opportunity").length;

  return (
    <div style={{ padding: "0 0 24px" }}>
      <Card
        style={{ borderRadius: 12, marginBottom: 16 }}
        bodyStyle={{ padding: 20 }}
      >
        <Row align="middle" justify="space-between" gutter={16}>
          <Col>
            <Space>
              <Select
                placeholder="过滤级别"
                allowClear
                style={{ width: 140 }}
                value={filterLevel}
                onChange={(v) => setFilterLevel(v)}
                options={[
                  { value: "critical", label: "🔴 严重" },
                  { value: "warning", label: "🟡 警告" },
                  { value: "opportunity", label: "🟢 机会" },
                ]}
              />
              <Select
                placeholder="过滤类型"
                allowClear
                style={{ width: 160 }}
                value={filterType}
                onChange={(v) => setFilterType(v)}
                options={[
                  { value: "sales_drop", label: "销售下降" },
                  { value: "ad_roi_critical", label: "ROI 严重异常" },
                  { value: "ad_ctr_low", label: "CTR 偏低" },
                  { value: "competitor_price_drop", label: "竞品降价" },
                  { value: "user_satisfaction_drop", label: "用户满意度" },
                ]}
              />
            </Space>
          </Col>
          <Col>
            <Space>
              <Button icon={<ReloadOutlined />} onClick={loadInsights}>
                刷新
              </Button>
              <Button type="primary" onClick={handleAnalyze} loading={loading}>
                🔍 重新分析
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={8}>
          <Card style={{ borderRadius: 12, borderLeft: "4px solid #ff4d4f" }}>
            <Statistic
              title="严重告警"
              value={criticalCount}
              valueStyle={{ color: "#ff4d4f" }}
              prefix="🔴"
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card style={{ borderRadius: 12, borderLeft: "4px solid #faad14" }}>
            <Statistic
              title="警告提醒"
              value={warningCount}
              valueStyle={{ color: "#faad14" }}
              prefix="🟡"
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card style={{ borderRadius: 12, borderLeft: "4px solid #52c41a" }}>
            <Statistic
              title="增长机会"
              value={opportunityCount}
              valueStyle={{ color: "#52c41a" }}
              prefix="🟢"
            />
          </Card>
        </Col>
      </Row>

      <Card
        title="AI 增长洞察列表"
        style={{ borderRadius: 12 }}
        extra={<Tag color="blue">共 {insights.length} 条</Tag>}
      >
        <Spin spinning={loading}>
          {insights.length > 0 ? (
            insights.map((ins, i) => <InsightCard key={i} insight={ins} />)
          ) : (
            <Empty description="暂无洞察数据，点击「重新分析」生成" />
          )}
        </Spin>
      </Card>
    </div>
  );
};

export default InsightsPage;