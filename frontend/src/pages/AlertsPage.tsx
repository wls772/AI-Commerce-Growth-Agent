import React, { useEffect, useState } from "react";
import {
  Card,
  List,
  Tag,
  Button,
  Space,
  Empty,
  Statistic,
  Row,
  Col,
  Modal,
  message,
} from "antd";
import {
  WarningOutlined,
  BugOutlined,
  ReloadOutlined,
  CheckOutlined,
  SoundOutlined,
} from "@ant-design/icons";
import { dashboardApi } from "../api/dashboardApi";
import type { AlertEvent } from "../api/dashboardApi";

const AlertsPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [alerts, setAlerts] = useState<AlertEvent[]>([]);
  const [summary, setSummary] = useState<any>(null);

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 15000);
    return () => clearInterval(timer);
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const data = await dashboardApi.getAlerts(true, undefined, 50);
      setAlerts(data.alerts);
      setSummary(data.summary);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleCheck = async () => {
    try {
      setLoading(true);
      await dashboardApi.checkAlerts();
      message.success("告警检查完成");
      loadData();
    } catch (e) {
      message.error("告警检查失败");
    }
  };

  const handleResolve = async () => {
    Modal.confirm({
      title: "确认解决此告警？",
      content: "解决后该告警将从活动列表中移除。",
      onOk: async () => {
        try {
          message.success("告警已解决");
          loadData();
        } catch (e) {
          message.error("操作失败");
        }
      },
    });
  };

  const levelTag = (level: string) => {
    const map: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
      critical: { color: "red", icon: <BugOutlined />, label: "严重" },
      warning: { color: "orange", icon: <WarningOutlined />, label: "警告" },
      medium: { color: "blue", icon: <SoundOutlined />, label: "中等" },
      low: { color: "default", icon: <SoundOutlined />, label: "低" },
    };
    const cfg = map[level] || map.low;
    return <Tag color={cfg.color} icon={cfg.icon}>{cfg.label}</Tag>;
  };

  return (
    <div style={{ padding: "0 0 24px" }}>
      {/* 告警摘要 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card
            style={{
              borderRadius: 12,
              border: `2px solid ${summary?.status === "critical" ? "#ff4d4f" : summary?.status === "warning" ? "#faad14" : "#52c41a"}`,
            }}
          >
            <Statistic
              title="当前状态"
              value={
                summary?.status === "critical"
                  ? "🔴 严重"
                  : summary?.status === "warning"
                  ? "🟡 警告"
                  : "🟢 正常"
              }
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card style={{ borderRadius: 12 }}>
            <Statistic
              title="未解决告警"
              value={summary?.total_unresolved || 0}
              valueStyle={{ color: "#ff4d4f" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card style={{ borderRadius: 12 }}>
            <Statistic
              title="严重级别"
              value={summary?.by_level?.critical || 0}
              valueStyle={{ color: "#ff4d4f" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card style={{ borderRadius: 12 }}>
            <Statistic
              title="警告级别"
              value={summary?.by_level?.warning || 0}
              valueStyle={{ color: "#faad14" }}
            />
          </Card>
        </Col>
      </Row>

      <Card
        title="活动告警列表"
        style={{ borderRadius: 12 }}
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadData}>
              刷新
            </Button>
            <Button type="primary" onClick={handleCheck} loading={loading}>
              🔍 立即检查
            </Button>
          </Space>
        }
      >
        {alerts.length > 0 ? (
          <List
            itemLayout="horizontal"
            dataSource={alerts}
            loading={loading}
            renderItem={(alert) => (
              <List.Item
                actions={[
                  <Button
                    key="resolve"
                    size="small"
                    icon={<CheckOutlined />}
                    onClick={() => handleResolve()}
                  >
                    解决
                  </Button>,
                ]}
              >
                <List.Item.Meta
                  avatar={
                    <div
                      style={{
                        width: 40,
                        height: 40,
                        borderRadius: 8,
                        background:
                          alert.alert_level === "critical" ? "#fff1f0" : "#fffbe6",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: 20,
                      }}
                    >
                      {alert.alert_level === "critical" ? "🔴" : "🟡"}
                    </div>
                  }
                  title={
                    <Space>
                      {levelTag(alert.alert_level)}
                      <span>{alert.message}</span>
                    </Space>
                  }
                  description={
                    <Space direction="vertical" size={4}>
                      <span style={{ fontSize: 12, color: "#8c8c8c" }}>
                        指标: {alert.metric_type} | 值: {alert.metric_value} | 阈值: {alert.threshold}
                      </span>
                      <span style={{ fontSize: 12, color: "#bfbfbf" }}>
                        {new Date(alert.created_time).toLocaleString("zh-CN")}
                      </span>
                    </Space>
                  }
                />
              </List.Item>
            )}
          />
        ) : (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description={
              <span style={{ color: "#52c41a" }}>✨ 当前无活动告警，一切正常</span>
            }
          />
        )}
      </Card>
    </div>
  );
};

export default AlertsPage;