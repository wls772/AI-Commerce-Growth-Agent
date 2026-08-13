import React, { useState, useEffect } from "react";
import {
  Card,
  Row,
  Col,
  Table,
  Tag,
  Button,
  Space,
  Modal,
  Form,
  Input,
  Statistic,
  Progress,
  Alert,
  Spin,
  Tooltip,
  Divider,
} from "antd";
import {
  ShoppingOutlined,
  GlobalOutlined,
  SyncOutlined,
  CheckCircleFilled,
  DislikeFilled,
  ExclamationCircleFilled,
  ThunderboltOutlined,
  ApiOutlined,
  ReloadOutlined,
  LinkOutlined,
  SafetyOutlined,
  CloudServerOutlined,
  DatabaseOutlined,
} from "@ant-design/icons";

interface PlatformStatus {
  platform: string;
  name: string;
  connected: boolean;
  lastSync: string;
  dataStats: {
    products: number;
    orders: number;
    reviews: number;
    campaigns: number;
  };
  tools: string[];
}

interface MCPTool {
  name: string;
  description: string;
  platform: string;
  category: string;
}

const PlatformConnectPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [platforms, setPlatforms] = useState<PlatformStatus[]>([]);
  const [tools, setTools] = useState<MCPTool[]>([]);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [selectedPlatform, setSelectedPlatform] = useState<string>("");
  const [authForm] = Form.useForm();
  const [syncing, setSyncing] = useState(false);
  const [mcpStatus, setMcpStatus] = useState<any>(null);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statusRes, toolsRes] = await Promise.all([
        fetch("/api/mcp/status"),
        fetch("/api/mcp/tools"),
      ]);

      const status = await statusRes.json();
      const toolsData = await toolsRes.json();

      setMcpStatus(status);

      // 构建平台状态
      const platformList: PlatformStatus[] = [
        {
          platform: "taobao",
          name: "淘宝/天猫",
          connected: false,
          lastSync: "-",
          dataStats: { products: 0, orders: 0, reviews: 0, campaigns: 0 },
          tools: [],
        },
        {
          platform: "jd",
          name: "京东",
          connected: false,
          lastSync: "-",
          dataStats: { products: 0, orders: 0, reviews: 0, campaigns: 0 },
          tools: [],
        },
        {
          platform: "internal",
          name: "内部数据",
          connected: true,
          lastSync: new Date().toLocaleString(),
          dataStats: { products: 50, orders: 120, reviews: 80, campaigns: 10 },
          tools: [],
        },
      ];

      // 从 stats 获取平台数据
      if (status.stats) {
        const stats = status.stats;
        platformList.forEach((p) => {
          p.tools = toolsData.tools
            ?.filter((t: MCPTool) => t.platform === p.platform)
            .map((t: MCPTool) => t.name) || [];
        });
      }

      setPlatforms(platformList);
      setTools(toolsData.tools || []);
    } catch (error) {
      console.error("Failed to fetch MCP data:", error);
      // 加载失败时显示 Mock 数据
      setPlatforms([
        {
          platform: "taobao",
          name: "淘宝/天猫",
          connected: false,
          lastSync: "-",
          dataStats: { products: 0, orders: 0, reviews: 0, campaigns: 0 },
          tools: ["taobao_search_products", "taobao_get_orders", "taobao_analyze_reviews"],
        },
        {
          platform: "jd",
          name: "京东",
          connected: false,
          lastSync: "-",
          dataStats: { products: 0, orders: 0, reviews: 0, campaigns: 0 },
          tools: ["jd_search_products", "jd_get_orders", "jd_analyze_reviews"],
        },
        {
          platform: "internal",
          name: "内部数据",
          connected: true,
          lastSync: new Date().toLocaleString(),
          dataStats: { products: 50, orders: 120, reviews: 80, campaigns: 10 },
          tools: ["internal_search_products", "internal_get_orders", "internal_analyze_reviews", "internal_get_ads_report"],
        },
      ]);
      setTools([
        { name: "internal_search_products", description: "搜索商品", platform: "internal", category: "product" },
        { name: "internal_get_orders", description: "查询订单", platform: "internal", category: "order" },
        { name: "internal_analyze_reviews", description: "分析评价", platform: "internal", category: "review" },
        { name: "internal_get_ads_report", description: "广告报表", platform: "internal", category: "ads" },
        { name: "taobao_search_products", description: "淘宝商品搜索", platform: "taobao", category: "product" },
        { name: "jd_search_products", description: "京东商品搜索", platform: "jd", category: "product" },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = (platform: string) => {
    setSelectedPlatform(platform);
    setShowAuthModal(true);
    authForm.resetFields();
  };

  const handleAuthSubmit = async (values: any) => {
    try {
      const response = await fetch("/mcp/auth", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          platform: selectedPlatform,
          app_key: values.app_key,
          app_secret: values.app_secret,
        }),
      });

      const result = await response.json();
      if (result.status === "pending") {
        Modal.success({
          title: "配置已提交",
          content: `${selectedPlatform} 平台配置已保存，请等待 OAuth 授权回调`,
        });
        setShowAuthModal(false);
        fetchData();
      }
    } catch (error) {
      Modal.error({
        title: "连接失败",
        content: "请检查配置是否正确",
      });
    }
  };

  const handleSync = async () => {
    setSyncing(true);
    try {
      const response = await fetch("/mcp/sync", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          platform: "",
          days: 7,
          data_types: ["products", "orders", "reviews", "ads"],
        }),
      });
      Modal.success({
        title: "同步任务已触发",
        content: "数据同步正在后台执行，请稍后刷新查看",
      });
    } catch (error) {
      Modal.error({
        title: "同步失败",
        content: "请检查 MCP Gateway 状态",
      });
    } finally {
      setSyncing(false);
    }
  };

  const getPlatformIcon = (platform: string) => {
    switch (platform) {
      case "taobao":
        return <ShoppingOutlined style={{ fontSize: 24, color: "#ff6a00" }} />;
      case "jd":
        return <GlobalOutlined style={{ fontSize: 24, color: "#e1251b" }} />;
      default:
        return <DatabaseOutlined style={{ fontSize: 24, color: "#52c41a" }} />;
    }
  };

  const connectionColumns = [
    {
      title: "平台",
      dataIndex: "name",
      key: "name",
      render: (_: string, record: PlatformStatus) => (
        <Space>
          {getPlatformIcon(record.platform)}
          <strong>{record.name}</strong>
        </Space>
      ),
    },
    {
      title: "连接状态",
      dataIndex: "connected",
      key: "connected",
      render: (connected: boolean) =>
        connected ? (
          <Tag color="success" icon={<CheckCircleFilled />}>
            已连接
          </Tag>
        ) : (
          <Tag color="warning" icon={<ExclamationCircleFilled />}>
            未连接
          </Tag>
        ),
    },
    {
      title: "商品",
      key: "products",
      render: (_: any, record: PlatformStatus) => (
        <span>{record.dataStats.products.toLocaleString()}</span>
      ),
    },
    {
      title: "订单",
      key: "orders",
      render: (_: any, record: PlatformStatus) => (
        <span>{record.dataStats.orders.toLocaleString()}</span>
      ),
    },
    {
      title: "评价",
      key: "reviews",
      render: (_: any, record: PlatformStatus) => (
        <span>{record.dataStats.reviews.toLocaleString()}</span>
      ),
    },
    {
      title: "可用工具",
      dataIndex: "tools",
      key: "tools",
      render: (toolList: string[]) => (
        <Space size={[4, 4]} wrap>
          {toolList.length > 0 ? (
            toolList.map((t) => (
              <Tag key={t} color="blue" style={{ margin: 2 }}>
                {t}
              </Tag>
            ))
          ) : (
            <Tag color="default">暂无</Tag>
          )}
        </Space>
      ),
    },
    {
      title: "最近同步",
      dataIndex: "lastSync",
      key: "lastSync",
    },
    {
      title: "操作",
      key: "action",
      render: (_: any, record: PlatformStatus) => (
        <Space>
          {!record.connected && (
            <Button
              type="link"
              icon={<LinkOutlined />}
              onClick={() => handleConnect(record.platform)}
            >
              授权连接
            </Button>
          )}
          <Button
            type="link"
            icon={<ReloadOutlined />}
            onClick={fetchData}
          >
            刷新
          </Button>
        </Space>
      ),
    },
  ];

  const toolColumns = [
    {
      title: "工具名",
      dataIndex: "name",
      key: "name",
      render: (name: string) => <code>{name}</code>,
    },
    {
      title: "描述",
      dataIndex: "description",
      key: "description",
    },
    {
      title: "平台",
      dataIndex: "platform",
      key: "platform",
      render: (platform: string) => {
        const colors: Record<string, string> = {
          taobao: "orange",
          jd: "red",
          internal: "green",
        };
        return <Tag color={colors[platform] || "default"}>{platform}</Tag>;
      },
    },
    {
      title: "分类",
      dataIndex: "category",
      key: "category",
      render: (category: string) => (
        <Tag color="blue">{category}</Tag>
      ),
    },
  ];

  return (
    <div style={{ padding: "0 0 24px" }}>
      {/* 页面标题 */}
      <Card
        style={{ marginBottom: 16, background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)" }}
        bodyStyle={{ padding: 24 }}
      >
        <Row gutter={24} align="middle">
          <Col span={16}>
            <h2 style={{ color: "#fff", margin: 0 }}>
              <CloudServerOutlined /> 数据源中心
            </h2>
            <p style={{ color: "rgba(255,255,255,0.85)", margin: "8px 0 0" }}>
              管理电商平台数据连接，实时同步商品、订单、评价、广告数据
            </p>
          </Col>
          <Col span={8}>
            <Space style={{ float: "right" }}>
              <Button
                type="primary"
                icon={<SyncOutlined spin={syncing} />}
                onClick={handleSync}
                loading={syncing}
                size="large"
              >
                一键同步所有平台
              </Button>
              <Button
                icon={<ReloadOutlined />}
                onClick={fetchData}
                size="large"
              >
                刷新
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      {/* 状态卡片 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="MCP Gateway"
              value={mcpStatus?.status === "running" ? "运行中" : "加载中"}
              prefix={<ThunderboltOutlined style={{ color: "#faad14" }} />}
              valueStyle={{ color: "#faad14" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="已注册工具"
              value={tools.length}
              prefix={<ApiOutlined />}
              valueStyle={{ color: "#1890ff" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="已连接平台"
              value={platforms.filter((p) => p.connected).length}
              suffix={`/ ${platforms.length}`}
              prefix={<GlobalOutlined />}
              valueStyle={{ color: platforms.filter((p) => p.connected).length > 0 ? "#52c41a" : "#999" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="总数据量"
              value={platforms.reduce(
                (sum, p) => sum + p.dataStats.products + p.dataStats.orders + p.dataStats.reviews,
                0
              )}
              prefix={<DatabaseOutlined />}
              valueStyle={{ color: "#722ed1" }}
            />
          </Card>
        </Col>
      </Row>

      {/* 连接状态表格 */}
      <Card
        title={
          <Space>
            <SafetyOutlined />
            <span>平台连接状态</span>
          </Space>
        }
        style={{ marginBottom: 16 }}
      >
        <Table
          columns={connectionColumns}
          dataSource={platforms}
          rowKey="platform"
          loading={loading}
          pagination={false}
        />
      </Card>

      {/* MCP 工具列表 */}
      <Card
        title={
          <Space>
            <ApiOutlined />
            <span>MCP 工具列表</span>
            <Tag color="blue">{tools.length} 个工具</Tag>
          </Space>
        }
      >
        <Table
          columns={toolColumns}
          dataSource={tools}
          rowKey="name"
          loading={loading}
          pagination={{ pageSize: 15 }}
          size="middle"
        />
      </Card>

      {/* 授权弹窗 */}
      <Modal
        title={`${selectedPlatform} 平台授权配置`}
        open={showAuthModal}
        onCancel={() => setShowAuthModal(false)}
        footer={null}
        width={500}
      >
        <Alert
          message="OAuth 2.0 授权"
          description="请输入您的 App Key 和 App Secret 完成平台授权"
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
        />
        <Form form={authForm} onFinish={handleAuthSubmit} layout="vertical">
          <Form.Item
            label="App Key"
            name="app_key"
            rules={[{ required: true, message: "请输入 App Key" }]}
          >
            <Input placeholder="请输入 App Key" />
          </Form.Item>
          <Form.Item
            label="App Secret"
            name="app_secret"
            rules={[{ required: true, message: "请输入 App Secret" }]}
          >
            <Input.Password placeholder="请输入 App Secret" />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                保存配置
              </Button>
              <Button onClick={() => setShowAuthModal(false)}>
                取消
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default PlatformConnectPage;