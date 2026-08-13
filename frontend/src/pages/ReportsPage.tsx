import React, { useEffect, useState } from "react";
import {
  Card,
  Button,
  Space,
  DatePicker,
  Empty,
  Tag,
  message,
  Row,
  Col,
  Spin,
} from "antd";
import {
  DownloadOutlined,
  ReloadOutlined,
  CalendarOutlined,
  FileTextOutlined,
  ThunderboltOutlined,
} from "@ant-design/icons";
import { dashboardApi } from "../api/dashboardApi";
import type { DailyReport } from "../api/dashboardApi";

const renderMarkdownSimple = (content: string) => {
  const lines = content.split("\n");
  const elements: React.ReactNode[] = [];
  let inList = false;

  lines.forEach((line, idx) => {
    if (line.startsWith("# ")) {
      elements.push(
        <h1 key={idx} style={{ fontSize: 20, fontWeight: 700, margin: "16px 0 8px", color: "#1677ff" }}>
          {line.slice(2)}
        </h1>
      );
    } else if (line.startsWith("## ")) {
      elements.push(
        <h2 key={idx} style={{ fontSize: 16, fontWeight: 600, margin: "16px 0 8px", color: "#262626" }}>
          {line.slice(3)}
        </h2>
      );
    } else if (line.startsWith("### ")) {
      elements.push(
        <h3 key={idx} style={{ fontSize: 14, fontWeight: 600, margin: "12px 0 6px", color: "#595959" }}>
          {line.slice(4)}
        </h3>
      );
    } else if (line.startsWith("- **") || line.startsWith("  - **") || line.startsWith("  • ")) {
      if (!inList) {
        inList = true;
      }
      const cleanLine = line.replace(/^[-*]\s*/, "").replace(/\*\*(.+?)\*\*/g, "$1");
      elements.push(
        <div key={idx} style={{ paddingLeft: 16, marginBottom: 2, color: "#262626", fontSize: 13 }}>
          • {cleanLine}
        </div>
      );
    } else if (line.startsWith("---")) {
      elements.push(<hr key={idx} style={{ margin: "16px 0", border: "none", borderTop: "1px solid #e8e8e8" }} />);
      inList = false;
    } else if (line.trim()) {
      inList = false;
      elements.push(
        <p key={idx} style={{ margin: "4px 0", color: "#262626", fontSize: 13, lineHeight: 1.6 }}>
          {line}
        </p>
      );
    }
  });

  return elements;
};

const ReportsPage: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [report, setReport] = useState<DailyReport | null>(null);

  useEffect(() => {
    loadReport();
  }, []);

  const loadReport = async (date?: string) => {
    try {
      setLoading(true);
      const data = date
        ? await dashboardApi.getReportByDate(date)
        : await dashboardApi.getDailyReport();
      setReport(data);
    } catch (e) {
      console.error(e);
      setReport(null);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    try {
      setGenerating(true);
      const today = new Date().toISOString().slice(0, 10);
      await dashboardApi.generateDailyReport(today);
      message.success("日报生成成功");
      await loadReport(today);
    } catch (e) {
      message.error("日报生成失败");
    } finally {
      setGenerating(false);
    }
  };

  const handleDateChange = (dates: any) => {
    if (dates && dates[0]) {
      const date = dates[0].format("YYYY-MM-DD");
      loadReport(date);
    }
  };

  const handleDownload = () => {
    if (!report) return;
    const blob = new Blob([report.content], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `daily_report_${report.report_date}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={{ padding: "0 0 24px" }}>
      <Card
        style={{ borderRadius: 12, marginBottom: 16 }}
        bodyStyle={{ padding: 16 }}
      >
        <Row align="middle" justify="space-between" gutter={16}>
          <Col>
            <Space>
              <Tag icon={<CalendarOutlined />} color="blue">选择日期</Tag>
              <DatePicker onChange={handleDateChange} placeholder="选择日期" />
            </Space>
          </Col>
          <Col>
            <Space>
              <Button icon={<ReloadOutlined />} onClick={() => loadReport()} loading={loading}>
                刷新
              </Button>
              <Button type="primary" icon={<ThunderboltOutlined />} onClick={handleGenerate} loading={generating}>
                立即生成日报
              </Button>
              <Button icon={<DownloadOutlined />} onClick={handleDownload} disabled={!report}>
                下载 Markdown
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      {loading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: 100 }}>
          <Spin size="large" tip="加载日报..." />
        </div>
      ) : report ? (
        <>
          <Card style={{ borderRadius: 12, marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={6}>
                <div style={{ color: "#8c8c8c", fontSize: 13 }}>日报日期</div>
                <div style={{ fontSize: 18, fontWeight: 600 }}>{report.report_date}</div>
              </Col>
              <Col span={6}>
                <div style={{ color: "#8c8c8c", fontSize: 13 }}>销售 GMV</div>
                <div style={{ fontSize: 18, fontWeight: 600, color: "#1677ff" }}>
                  ¥{report.sales_data?.gmv?.toLocaleString() || "N/A"}
                </div>
              </Col>
              <Col span={6}>
                <div style={{ color: "#8c8c8c", fontSize: 13 }}>广告 ROI</div>
                <div style={{ fontSize: 18, fontWeight: 600, color: "#faad14" }}>
                  {report.ad_data?.roi?.toFixed(1) || "N/A"}%
                </div>
              </Col>
              <Col span={6}>
                <div style={{ color: "#8c8c8c", fontSize: 13 }}>洞察数量</div>
                <div style={{ fontSize: 18, fontWeight: 600, color: "#52c41a" }}>
                  {report.insight_data?.length || 0} 条
                </div>
              </Col>
            </Row>
          </Card>

          <Card
            title={
              <span>
                <FileTextOutlined /> AI 运营日报 - {report.report_date}
              </span>
            }
            style={{ borderRadius: 12 }}
          >
            <div
              style={{
                maxHeight: 600,
                overflowY: "auto",
                padding: 24,
                background: "#fafafa",
                borderRadius: 8,
                border: "1px solid #f0f0f0",
              }}
            >
              {renderMarkdownSimple(report.content)}
            </div>
          </Card>
        </>
      ) : (
        <Card style={{ borderRadius: 12 }}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description={
              <Space direction="vertical" size={8}>
                <span>暂无日报</span>
                <Button type="primary" onClick={handleGenerate}>
                  立即生成今日日报
                </Button>
              </Space>
            }
          />
        </Card>
      )}
    </div>
  );
};

export default ReportsPage;