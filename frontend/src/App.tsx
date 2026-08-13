import React, { useState, useEffect } from "react";
import { Layout, theme, ConfigProvider, Tag, Badge, Dropdown, Avatar, Space } from "antd";
import {
  DashboardOutlined,
  BulbOutlined,
  FileTextOutlined,
  AlertOutlined,
  ProfileOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  ThunderboltOutlined,
  RobotOutlined,
  ExperimentOutlined,
  DatabaseOutlined,
  SafetyOutlined,
  UserOutlined,
  MonitorOutlined,
  DollarOutlined,
  EditOutlined,
  LogoutOutlined,
  SettingOutlined,
  MessageOutlined,
  CloudUploadOutlined,
  ApiOutlined,
  SolutionOutlined,
} from "@ant-design/icons";
import zhCN from "antd/locale/zh_CN";
import OverviewPage from "./pages/OverviewPage";
import InsightsPage from "./pages/InsightsPage";
import ReportsPage from "./pages/ReportsPage";
import AlertsPage from "./pages/AlertsPage";
import TasksPage from "./pages/TasksPage";
import AgentLogsPage from "./pages/AgentLogsPage";
import GrowthPlansPage from "./pages/GrowthPlansPage";
import ExperimentsPage from "./pages/ExperimentsPage";
import StrategyMemoryPage from "./pages/StrategyMemoryPage";
import LoginPage from "./pages/LoginPage";
import SystemPage from "./pages/SystemPage";
import AgentMonitorPage from "./pages/AgentMonitorPage";
import LLMCostPage from "./pages/LLMCostPage";
import PromptManagementPage from "./pages/PromptManagementPage";
import CopilotPage from "./pages/CopilotPage";
import DataCenterPage from "./pages/DataCenterPage";
import ModelCenterPage from "./pages/ModelCenterPage";
import KnowledgeCenterPage from "./pages/KnowledgeCenterPage";
import PlatformConnectPage from "./pages/PlatformConnectPage";
import { getStoredUser, isAuthenticated, authApi } from "./api/enterpriseApi";

const { Header, Sider, Content } = Layout;

type MenuKey =
  | "overview"
  | "insights"
  | "reports"
  | "alerts"
  | "tasks"
  | "agents"
  | "growth_plans"
  | "experiments"
  | "strategy_memory"
  | "system"
  | "agent_monitor"
  | "llm_cost"
  | "prompt_mgmt"
  | "copilot"
  | "data_center"
  | "model_center"
  | "knowledge_center"
  | "platform_connect";

interface MenuItemConfig {
  key: MenuKey;
  icon: React.ReactNode;
  label: string;
  group: string;
}

const menuConfig: MenuItemConfig[] = [
  { key: "copilot", icon: <MessageOutlined />, label: "AI 助手", group: "AI Copilot" },
  { key: "data_center", icon: <CloudUploadOutlined />, label: "数据中心", group: "AI Copilot" },
  { key: "knowledge_center", icon: <SolutionOutlined />, label: "知识库", group: "AI Copilot" },
  { key: "model_center", icon: <ApiOutlined />, label: "模型中心", group: "AI Copilot" },
  { key: "overview", icon: <DashboardOutlined />, label: "经营概览", group: "数据看板" },
  { key: "insights", icon: <BulbOutlined />, label: "AI 增长洞察", group: "数据看板" },
  { key: "reports", icon: <FileTextOutlined />, label: "运营日报", group: "数据看板" },
  { key: "alerts", icon: <AlertOutlined />, label: "异常监控", group: "数据看板" },
  { key: "tasks", icon: <ProfileOutlined />, label: "策略任务", group: "运营管理" },
  { key: "agents", icon: <RobotOutlined />, label: "Agent 执行", group: "运营管理" },
  { key: "growth_plans", icon: <ThunderboltOutlined />, label: "AI 任务中心", group: "自主增长" },
  { key: "experiments", icon: <ExperimentOutlined />, label: "增长实验", group: "自主增长" },
  { key: "strategy_memory", icon: <DatabaseOutlined />, label: "策略记忆", group: "自主增长" },
  { key: "agent_monitor", icon: <MonitorOutlined />, label: "Agent 监控", group: "企业管理" },
  { key: "llm_cost", icon: <DollarOutlined />, label: "LLM 成本", group: "企业管理" },
  { key: "prompt_mgmt", icon: <EditOutlined />, label: "Prompt 管理", group: "企业管理" },
  { key: "system", icon: <SettingOutlined />, label: "系统管理", group: "企业管理" },
  { key: "platform_connect", icon: <ApiOutlined />, label: "数据源中心", group: "AI Copilot" },
];

const App: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [selectedKey, setSelectedKey] = useState<MenuKey>("overview");
  const [authenticated, setAuthenticated] = useState(isAuthenticated());
  const [currentUser, setCurrentUser] = useState<any>(getStoredUser());
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  useEffect(() => {
    const checkAuth = () => {
      const user = getStoredUser();
      if (user) {
        setAuthenticated(true);
        setCurrentUser(user);
      } else {
        setAuthenticated(false);
      }
    };
    checkAuth();
  }, [authenticated]);

  const handleLoginSuccess = () => {
    setAuthenticated(true);
    setCurrentUser(getStoredUser());
  };

  const handleLogout = () => {
    authApi.logout();
    setAuthenticated(false);
    setCurrentUser(null);
  };

  const renderPage = () => {
    switch (selectedKey) {
      case "copilot":
        return <CopilotPage />;
      case "data_center":
        return <DataCenterPage />;
      case "model_center":
        return <ModelCenterPage />;
      case "knowledge_center":
        return <KnowledgeCenterPage />;
      case "platform_connect":
        return <PlatformConnectPage />;
      case "overview":
        return <OverviewPage />;
      case "insights":
        return <InsightsPage />;
      case "reports":
        return <ReportsPage />;
      case "alerts":
        return <AlertsPage />;
      case "tasks":
        return <TasksPage />;
      case "agents":
        return <AgentLogsPage />;
      case "growth_plans":
        return <GrowthPlansPage />;
      case "experiments":
        return <ExperimentsPage />;
      case "strategy_memory":
        return <StrategyMemoryPage />;
      case "system":
        return <SystemPage />;
      case "agent_monitor":
        return <AgentMonitorPage />;
      case "llm_cost":
        return <LLMCostPage />;
      case "prompt_mgmt":
        return <PromptManagementPage />;
      default:
        return <OverviewPage />;
    }
  };

  const currentPage = menuConfig.find((m) => m.key === selectedKey);

  if (!authenticated) {
    return (
      <ConfigProvider
        locale={zhCN}
        theme={{
          token: {
            colorPrimary: "#1677ff",
            borderRadius: 8,
          },
        }}
      >
        <LoginPage onLoginSuccess={handleLoginSuccess} />
      </ConfigProvider>
    );
  }

  const userMenuItems: any = [
    {
      key: "profile",
      icon: <UserOutlined />,
      label: "个人信息",
      disabled: true,
    },
    {
      key: "role",
      icon: <SafetyOutlined />,
      label: `角色: ${currentUser?.role}`,
      disabled: true,
    },
    { type: "divider" },
    {
      key: "logout",
      icon: <LogoutOutlined />,
      label: "退出登录",
    },
  ];

  const groups: Record<string, MenuItemConfig[]> = {};
  menuConfig.forEach((item) => {
    if (!groups[item.group]) groups[item.group] = [];
    groups[item.group].push(item);
  });

  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: "#1677ff",
          borderRadius: 8,
          fontSize: 14,
        },
      }}
    >
      <Layout style={{ height: "100vh" }}>
        <Sider
          trigger={null}
          collapsible
          collapsed={collapsed}
          width={220}
          theme="dark"
          style={{ boxShadow: "2px 0 8px rgba(0,0,0,0.05)", height: "100vh", position: "sticky", top: 0, display: "flex", flexDirection: "column", overflow: "hidden" }}
        >
          <div
            style={{
              height: 56,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              borderBottom: "1px solid rgba(255,255,255,0.1)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <ThunderboltOutlined style={{ fontSize: 24, color: "#1677ff" }} />
              {!collapsed && (
                <div style={{ color: "#fff", fontSize: 15, fontWeight: 600 }}>
                  AI Growth
                </div>
              )}
            </div>
          </div>
          <div style={{ padding: "8px 0", overflow: "auto", flex: 1, minHeight: 0 }}>
            {Object.entries(groups).map(([groupName, items]) => (
              <div key={groupName}>
                {!collapsed && (
                  <div
                    style={{
                      padding: "8px 16px 4px",
                      color: "rgba(255,255,255,0.45)",
                      fontSize: 12,
                      fontWeight: 500,
                      letterSpacing: 0.5,
                    }}
                  >
                    {groupName}
                  </div>
                )}
                {items.map((item) => {
                  const isSelected = selectedKey === item.key;
                  return (
                    <div
                      key={item.key}
                      role="button"
                      tabIndex={0}
                      aria-selected={isSelected}
                      onClick={() => setSelectedKey(item.key)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          setSelectedKey(item.key);
                        }
                      }}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        padding: collapsed ? "12px 0" : "10px 16px",
                        margin: "0 8px 4px",
                        borderRadius: 6,
                        cursor: "pointer",
                        color: isSelected ? "#fff" : "rgba(255,255,255,0.75)",
                        background: isSelected ? "#1677ff" : "transparent",
                        transition: "all 0.15s ease",
                        fontSize: 14,
                        userSelect: "none",
                        outline: "none",
                      }}
                      onMouseEnter={(e) => {
                        if (!isSelected) {
                          (e.currentTarget as HTMLElement).style.background = "rgba(255,255,255,0.08)";
                          (e.currentTarget as HTMLElement).style.color = "#fff";
                        }
                      }}
                      onMouseLeave={(e) => {
                        if (!isSelected) {
                          (e.currentTarget as HTMLElement).style.background = "transparent";
                          (e.currentTarget as HTMLElement).style.color = "rgba(255,255,255,0.75)";
                        }
                      }}
                    >
                      <span style={{ fontSize: 16, width: 20, textAlign: "center", flexShrink: 0 }}>
                        {item.icon}
                      </span>
                      {!collapsed && (
                        <span style={{ marginLeft: 10, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {item.label}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </Sider>
        <Layout style={{ flex: 1, display: "flex", flexDirection: "column", minHeight: 0, height: "100%", overflow: "hidden" }}>
          <Header
            style={{
              padding: "0 24px",
              background: colorBgContainer,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              boxShadow: "0 1px 4px rgba(0,0,0,0.08)",
              position: "sticky",
              top: 0,
              zIndex: 10,
              flexShrink: 0,
              height: 56,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
              {React.createElement(
                collapsed ? MenuUnfoldOutlined : MenuFoldOutlined,
                {
                  style: { fontSize: 18, cursor: "pointer" },
                  onClick: () => setCollapsed(!collapsed),
                }
              )}
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <DatabaseOutlined style={{ color: "#1677ff" }} />
                <span style={{ fontSize: 16, fontWeight: 600 }}>
                  AI 增长驾驶舱
                </span>
                <Tag color="blue" style={{ marginLeft: 4 }}>
                  {currentPage?.label}
                </Tag>
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
              <Space>
                <Badge status="success" text="系统正常" />
                <Tag color="green">v1.0.0 企业版</Tag>
              </Space>
              <Dropdown
                menu={{
                  items: userMenuItems,
                  onClick: ({ key }) => {
                    if (key === "logout") {
                      handleLogout();
                    }
                  },
                }}
                placement="bottomRight"
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    cursor: "pointer",
                    padding: "4px 8px",
                    borderRadius: 4,
                  }}
                  onMouseEnter={(e) => {
                    (e.currentTarget as HTMLElement).style.background = "#f5f5f5";
                  }}
                  onMouseLeave={(e) => {
                    (e.currentTarget as HTMLElement).style.background = "transparent";
                  }}
                >
                  <Avatar
                    size="small"
                    style={{ backgroundColor: "#1677ff" }}
                  >
                    {currentUser?.username?.[0]?.toUpperCase() || "U"}
                  </Avatar>
                  <span>{currentUser?.username || "User"}</span>
                </div>
              </Dropdown>
            </div>
          </Header>
          <Content
            style={{
              margin: 16,
              padding: 0,
              flex: 1,
              minHeight: 0,
              overflow: "hidden",
              background: "transparent",
              borderRadius: borderRadiusLG,
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div
              style={{
                flex: 1,
                minHeight: 0,
                overflowY: "auto",
                overflowX: "hidden",
                paddingRight: 4,
              }}
            >
              {renderPage()}
            </div>
          </Content>
        </Layout>
      </Layout>
    </ConfigProvider>
  );
};

export default App;
