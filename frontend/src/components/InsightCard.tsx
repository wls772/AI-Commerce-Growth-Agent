import React from "react";
import { Card, Tag, Typography } from "antd";
import {
  WarningOutlined,
  BugOutlined,
  RiseOutlined,
  ThunderboltOutlined,
  SolutionOutlined,
} from "@ant-design/icons";
import type { Insight } from "../api/dashboardApi";

const { Text, Paragraph } = Typography;

interface InsightCardProps {
  insight: Insight;
  onAcknowledge?: (id: string) => void;
}

const levelConfig: Record<string, { color: string; bg: string; icon: React.ReactNode; label: string }> = {
  critical: {
    color: "#ff4d4f",
    bg: "#fff1f0",
    icon: <BugOutlined />,
    label: "严重",
  },
  warning: {
    color: "#faad14",
    bg: "#fffbe6",
    icon: <WarningOutlined />,
    label: "警告",
  },
  opportunity: {
    color: "#52c41a",
    bg: "#f6ffed",
    icon: <RiseOutlined />,
    label: "机会",
  },
  info: {
    color: "#1677ff",
    bg: "#e6f4ff",
    icon: <ThunderboltOutlined />,
    label: "信息",
  },
};

export const InsightCard: React.FC<InsightCardProps> = ({ insight }) => {
  const config = levelConfig[insight.level] || levelConfig.info;

  return (
    <Card
      size="small"
      style={{
        borderRadius: 10,
        border: `1px solid ${config.color}30`,
        background: config.bg,
        marginBottom: 12,
      }}
      bodyStyle={{ padding: "14px 16px" }}
    >
      <div style={{ display: "flex", gap: 12 }}>
        <div
          style={{
            width: 40,
            height: 40,
            borderRadius: 10,
            background: config.color,
            color: "#fff",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 20,
            flexShrink: 0,
          }}
        >
          {config.icon}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
            <Tag color={config.color} style={{ margin: 0 }}>
              {config.label}
            </Tag>
            <Text strong style={{ fontSize: 14 }}>
              {insight.title}
            </Text>
          </div>
          <Paragraph
            style={{ marginBottom: 6, color: "#595959" }}
            ellipsis={{ rows: 2, expandable: true, symbol: "展开" }}
          >
            {insight.reason}
          </Paragraph>
          {insight.suggestion && (
            <div
              style={{
                background: "#fff",
                borderRadius: 6,
                padding: "8px 12px",
                border: "1px dashed #d9d9d9",
                display: "flex",
                alignItems: "flex-start",
                gap: 6,
              }}
            >
              <SolutionOutlined style={{ color: "#1677ff", marginTop: 3 }} />
              <Text style={{ fontSize: 13, color: "#262626" }}>{insight.suggestion}</Text>
            </div>
          )}
        </div>
      </div>
    </Card>
  );
};

export default InsightCard;