import React from "react";
import ReactECharts from "echarts-for-react";
import type { TrendPoint } from "../api/dashboardApi";

interface MetricTrendChartProps {
  data: TrendPoint[];
  metrics?: Array<{ key: keyof TrendPoint; name: string; color: string }>;
  height?: number;
}

const defaultMetrics = [
  { key: "gmv" as const, name: "GMV", color: "#1677ff" },
  { key: "orders" as const, name: "订单量", color: "#52c41a" },
];

export const MetricTrendChart: React.FC<MetricTrendChartProps> = ({
  data,
  metrics = defaultMetrics,
  height = 300,
}) => {
  const option = {
    tooltip: {
      trigger: "axis",
      backgroundColor: "rgba(0,0,0,0.8)",
      borderColor: "#333",
      textStyle: { color: "#fff" },
    },
    legend: {
      data: metrics.map((m) => m.name),
      top: 0,
      textStyle: { color: "#666" },
    },
    grid: { left: 50, right: 50, top: 40, bottom: 30 },
    xAxis: {
      type: "category",
      data: data.map((d) => d.date.slice(5)),
      axisLine: { lineStyle: { color: "#e8e8e8" } },
      axisLabel: { color: "#666" },
    },
    yAxis: {
      type: "value",
      axisLine: { lineStyle: { color: "#e8e8e8" } },
      axisLabel: { color: "#666" },
      splitLine: { lineStyle: { color: "#f0f0f0" } },
    },
    series: metrics.map((m) => ({
      name: m.name,
      type: "line",
      smooth: true,
      data: data.map((d) => d[m.key]),
      lineStyle: { width: 2, color: m.color },
      itemStyle: { color: m.color },
      areaStyle: {
        color: {
          type: "linear",
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: m.color + "40" },
            { offset: 1, color: m.color + "05" },
          ],
        },
      },
    })),
  };

  return <ReactECharts option={option} style={{ height }} notMerge />;
};

export default MetricTrendChart;