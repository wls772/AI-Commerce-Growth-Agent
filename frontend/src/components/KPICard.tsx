import React from "react";
import { Card, Tag } from "antd";
import {
  ArrowUpOutlined,
  ArrowDownOutlined,
} from "@ant-design/icons";

interface KPICardProps {
  title: string;
  value: number | string;
  suffix?: string;
  prefix?: React.ReactNode;
  changePercent?: number;
  changeLabel?: string;
  status?: "up" | "down" | "neutral";
  color?: string;
  icon?: React.ReactNode;
  description?: string;
  loading?: boolean;
}

const formatNumber = (num: number): string => {
  if (num >= 100000000) return `${(num / 100000000).toFixed(2)}亿`;
  if (num >= 10000) return `${(num / 10000).toFixed(1)}万`;
  if (num >= 1000) return num.toLocaleString();
  return num.toFixed(2);
};

export const KPICard: React.FC<KPICardProps> = ({
  title,
  value,
  suffix,
  changePercent,
  color,
  icon,
  description,
  loading,
}) => {
  const isUp = (changePercent ?? 0) >= 0;

  return (
    <Card
      loading={loading}
      style={{
        borderRadius: 12,
        borderLeft: `4px solid ${color || "#1677ff"}`,
        boxShadow: "0 2px 8px rgba(0,0,0,0.06)",
      }}
      bodyStyle={{ padding: "16px 20px" }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <div
            style={{
              color: "#8c8c8c",
              fontSize: 13,
              marginBottom: 8,
              display: "flex",
              alignItems: "center",
              gap: 6,
            }}
          >
            {icon}
            {title}
          </div>
          <div
            style={{
              fontSize: 26,
              fontWeight: 600,
              color: "#262626",
              lineHeight: 1.2,
            }}
          >
            {typeof value === "number" ? formatNumber(value) : value}
            {suffix && (
              <span style={{ fontSize: 14, color: "#8c8c8c", marginLeft: 4 }}>{suffix}</span>
            )}
          </div>
        </div>
        {typeof changePercent === "number" && (
          <Tag
            color={isUp ? "red" : "green"}
            style={{
              borderRadius: 8,
              fontSize: 12,
              padding: "2px 8px",
              display: "flex",
              alignItems: "center",
              gap: 2,
            }}
          >
            {isUp ? <ArrowUpOutlined /> : <ArrowDownOutlined />}
            {changePercent > 0 ? "+" : ""}
            {changePercent}%
          </Tag>
        )}
      </div>
      {description && (
        <div style={{ marginTop: 8, fontSize: 12, color: "#bfbfbf" }}>{description}</div>
      )}
    </Card>
  );
};

export default KPICard;