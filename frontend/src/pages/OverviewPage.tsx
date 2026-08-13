import React, { useEffect, useState } from "react";
import { Card, Row, Col, Spin, Tag, Progress, Statistic } from "antd";
import {
  DollarOutlined,
  ShoppingCartOutlined,
  RiseOutlined,
  AimOutlined,
  FundOutlined,
  SafetyCertificateOutlined,
} from "@ant-design/icons";
import KPICard from "../components/KPICard";
import MetricTrendChart from "../components/MetricTrendChart";
import InsightCard from "../components/InsightCard";
import { dashboardApi } from "../api/dashboardApi";
import type { OverviewMetrics, TrendPoint, Insight } from "../api/dashboardApi";

const OverviewPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState<OverviewMetrics | null>(null);
  const [trend, setTrend] = useState<TrendPoint[]>([]);
  const [insights, setInsights] = useState<Insight[]>([]);

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 30000);
    return () => clearInterval(timer);
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [overviewData, trendData, insightsData] = await Promise.all([
        dashboardApi.getOverview(),
        dashboardApi.getTrend(7),
        dashboardApi.getInsights(undefined, undefined, 5),
      ]);
      setOverview(overviewData);
      setTrend(trendData);
      setInsights(insightsData);
    } catch (e) {
      console.error("加载 Dashboard 数据失败:", e);
    } finally {
      setLoading(false);
    }
  };

  if (loading && !overview) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: 100 }}>
        <Spin size="large" tip="加载经营数据..." />
      </div>
    );
  }

  if (!overview) {
    return <div style={{ padding: 40, textAlign: "center", color: "#999" }}>暂无数据，请确认后端服务已启动</div>;
  }

  const { sales, advertising, user, overall_health } = overview;

  const healthColor =
    overall_health.status === "excellent"
      ? "#52c41a"
      : overall_health.status === "good"
      ? "#1677ff"
      : overall_health.status === "warning"
      ? "#faad14"
      : "#ff4d4f";

  return (
    <div style={{ padding: "0 0 24px" }}>
      {/* 顶部健康度条 */}
      <Card
        style={{
          borderRadius: 12,
          marginBottom: 16,
          background: `linear-gradient(135deg, ${healthColor}10 0%, #fff 100%)`,
          border: `1px solid ${healthColor}30`,
        }}
        bodyStyle={{ padding: "16px 24px" }}
      >
        <Row align="middle" gutter={24}>
          <Col flex="auto">
            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
              <SafetyCertificateOutlined style={{ fontSize: 40, color: healthColor }} />
              <div>
                <div style={{ fontSize: 14, color: "#8c8c8c" }}>AI 经营健康度</div>
                <div style={{ fontSize: 28, fontWeight: 600, color: healthColor }}>
                  {overall_health.score}
                  <span style={{ fontSize: 14, marginLeft: 8, color: "#8c8c8c" }}>
                    / 100 · {overall_health.status}
                  </span>
                </div>
              </div>
            </div>
          </Col>
          <Col flex="auto">
            <Row gutter={16}>
              {Object.entries(overall_health.dimension_scores || {}).map(([dim, score]) => {
                const dimLabels: Record<string, string> = {
                  sales: "销售",
                  advertising_roi: "广告ROI",
                  advertising_ctr: "广告CTR",
                  user_satisfaction: "用户满意度",
                };
                return (
                  <Col span={6} key={dim}>
                    <Progress
                      percent={Math.round(score)}
                      size="small"
                      strokeColor={score >= 60 ? "#52c41a" : "#faad14"}
                      format={(p) => `${dimLabels[dim] || dim} ${p}分`}
                    />
                  </Col>
                );
              })}
            </Row>
          </Col>
        </Row>
      </Card>

      {/* KPI 卡片 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPICard
            title="GMV 销售额"
            value={sales.gmv}
            prefix="¥"
            changePercent={sales.gmv_change_pct}
            color="#1677ff"
            icon={<DollarOutlined />}
          />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPICard
            title="订单量"
            value={sales.orders}
            suffix="单"
            color="#52c41a"
            icon={<ShoppingCartOutlined />}
          />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPICard
            title="客单价"
            value={sales.avg_order_value}
            prefix="¥"
            color="#722ed1"
            icon={<AimOutlined />}
          />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPICard
            title="ROI"
            value={advertising.roi}
            suffix="%"
            color="#faad14"
            icon={<FundOutlined />}
          />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPICard
            title="CTR 点击率"
            value={advertising.ctr}
            suffix="%"
            color="#eb2f96"
            icon={<RiseOutlined />}
          />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPICard
            title="转化率"
            value={sales.conversion_rate}
            suffix="%"
            color="#13c2c2"
            icon={<ShoppingCartOutlined />}
          />
        </Col>
      </Row>

      {/* 趋势图 + AI 洞察 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={14}>
          <Card
            title={<span><FundOutlined /> 7 日经营趋势</span>}
            style={{ borderRadius: 12 }}
            extra={<Tag color="blue">实时</Tag>}
          >
            <MetricTrendChart
              data={trend}
              metrics={[
                { key: "gmv", name: "GMV(万)", color: "#1677ff" },
                { key: "orders", name: "订单量", color: "#52c41a" },
              ]}
              height={280}
            />
          </Card>
        </Col>
        <Col xs={24} lg={10}>
          <Card
            title={<span><SafetyCertificateOutlined /> 今日 AI 洞察</span>}
            style={{ borderRadius: 12 }}
            extra={<Tag color="orange">{insights.length} 条</Tag>}
          >
            <div style={{ maxHeight: 280, overflowY: "auto" }}>
              {insights.length > 0 ? (
                insights.map((ins, i) => <InsightCard key={i} insight={ins} />)
              ) : (
                <div style={{ textAlign: "center", color: "#bfbfbf", padding: 40 }}>
                  <RiseOutlined style={{ fontSize: 40, marginBottom: 12 }} />
                  <div>暂无异常，经营状况良好</div>
                </div>
              )}
            </div>
          </Card>
        </Col>
      </Row>

      {/* 广告与用户指标 */}
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <Card title={<span>📣 广告投放概览</span>} style={{ borderRadius: 12 }}>
            <Row gutter={16}>
              <Col span={12}>
                <Statistic
                  title="投放花费"
                  value={advertising.spend}
                  prefix="¥"
                  valueStyle={{ color: "#cf1322" }}
                />
              </Col>
              <Col span={12}>
                <Statistic
                  title="转化收入"
                  value={advertising.revenue}
                  prefix="¥"
                  valueStyle={{ color: "#3f8600" }}
                />
              </Col>
              <Col span={12}>
                <Statistic title="点击数" value={advertising.clicks} />
              </Col>
              <Col span={12}>
                <Statistic title="转化数" value={advertising.conversions} />
              </Col>
              <Col span={12}>
                <Statistic title="活动数" value={advertising.campaign_count} />
              </Col>
              <Col span={12}>
                <Statistic title="CVR 转化率" value={advertising.cvr} suffix="%" />
              </Col>
            </Row>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title={<span>👥 用户反馈概览</span>} style={{ borderRadius: 12 }}>
            <Row gutter={16}>
              <Col span={12}>
                <Statistic
                  title="好评率"
                  value={user.positive_rate}
                  suffix="%"
                  valueStyle={{
                    color: user.positive_rate >= 70 ? "#3f8600" : "#cf1322",
                  }}
                />
              </Col>
              <Col span={12}>
                <Statistic title="评论总数" value={user.total_reviews} />
              </Col>
              <Col span={12}>
                <Statistic title="活跃用户(估)" value={user.active_users_estimate} />
              </Col>
              <Col span={12}>
                <Statistic title="新增用户(估)" value={user.new_users_estimate} />
              </Col>
              <Col span={24}>
                <div style={{ marginTop: 8 }}>
                  <Progress
                    percent={Math.round(user.positive_rate)}
                    strokeColor={user.positive_rate >= 70 ? "#52c41a" : "#faad14"}
                    format={(p) => `用户满意度 ${p}%`}
                  />
                </div>
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default OverviewPage;