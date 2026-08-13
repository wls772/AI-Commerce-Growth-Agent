/**
 * Dashboard API 客户端
 * 封装后端 API 调用
 */

import axios from "axios";

const API_BASE = "/api";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    console.error("[DashboardAPI] 请求失败:", error.message);
    return Promise.reject(error);
  }
);

export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
  timestamp?: string;
}

export interface OverviewMetrics {
  date: string;
  sales: {
    gmv: number;
    orders: number;
    avg_order_value: number;
    total_sales: number;
    unique_products: number;
    gmv_change_pct: number;
    conversion_rate: number;
  };
  advertising: {
    impressions: number;
    clicks: number;
    spend: number;
    conversions: number;
    revenue: number;
    ctr: number;
    cpc: number;
    cvr: number;
    roi: number;
    campaign_count: number;
  };
  user: {
    total_reviews: number;
    positive_rate: number;
    new_users_estimate: number;
    active_users_estimate: number;
    user_satisfaction: number;
  };
  content: {
    exposure: number;
    engagement: number;
    conversion: number;
    content_score: number;
  };
  overall_health: {
    score: number;
    status: string;
    dimension_scores: Record<string, number>;
  };
}

export interface TrendPoint {
  date: string;
  gmv: number;
  orders: number;
  conversion_rate: number;
  ctr: number;
  cvr: number;
  roi: number;
  ad_spend: number;
}

export interface Insight {
  id?: string;
  type: string;
  level: string;
  title: string;
  reason: string;
  suggestion: string;
  metric_value: number;
  threshold: number;
  source?: string;
  created_time?: string;
  resolved?: boolean;
}

export interface AlertEvent {
  id: string;
  rule_id: string;
  alert_level: string;
  metric_type: string;
  metric_value: number;
  threshold: number;
  message: string;
  resolved: boolean;
  resolved_time?: string;
  created_time: string;
}

export interface AgentLog {
  id: string;
  agent_name: string;
  task: string;
  status: string;
  duration_ms: number;
  input_summary: string;
  output_summary: string;
  result_data?: any;
  error_message: string;
  created_time: string;
}

export interface AgentStats {
  period_hours: number;
  total_executions: number;
  avg_duration_ms: number;
  success_count: number;
  failed_count: number;
  success_rate: number;
  by_agent: Record<string, { success: number; failed: number }>;
}

export interface StrategyTask {
  id: string;
  title: string;
  description: string;
  priority: string;
  status: string;
  agent_name: string;
  source_insight: string;
  action_steps: string[];
  created_time: string;
  updated_time: string;
  completed_time?: string;
}

export interface DailyReport {
  id: string;
  report_date: string;
  sales_data?: any;
  ad_data?: any;
  user_data?: any;
  competitor_data?: any;
  insight_data?: Insight[];
  content: string;
  content_type: string;
  created_time: string;
}

// ==================== API Methods ====================

export const dashboardApi = {
  getOverview: () =>
    api.get<ApiResponse<OverviewMetrics>>("/dashboard/overview").then((r) => r.data.data),

  getTrend: (days: number = 7) =>
    api
      .get<ApiResponse<{ days: number; trend: TrendPoint[] }>>(
        `/dashboard/overview/trend?days=${days}`
      )
      .then((r) => r.data.data.trend),

  getInsights: (level?: string, type?: string, limit: number = 20) =>
    api
      .get<ApiResponse<{ total: number; insights: Insight[] }>>("/dashboard/insights", {
        params: { level, type, limit },
      })
      .then((r) => r.data.data.insights),

  triggerInsightAnalysis: () =>
    api
      .post<
        ApiResponse<{
          insights_generated: number;
          alerts_triggered: number;
          insights: Insight[];
          alerts: any[];
        }>
      >("/dashboard/insights/analyze")
      .then((r) => r.data.data),

  getDailyReport: () =>
    api.get<ApiResponse<DailyReport | null>>("/dashboard/reports/daily").then((r) => r.data.data),

  generateDailyReport: (reportDate?: string) =>
    api
      .post<
        ApiResponse<{
          report_id: string;
          report_date: string;
          content: string;
          content_type: string;
          metrics: any;
          insights_count: number;
        }>
      >("/dashboard/reports/daily/generate", null, { params: { report_date: reportDate } })
      .then((r) => r.data.data),

  getReportByDate: (date: string) =>
    api
      .get<ApiResponse<DailyReport>>(`/dashboard/reports/${date}`)
      .then((r) => r.data.data),

  getAgentLogs: (agentName?: string, status?: string, hours: number = 24, limit: number = 50) =>
    api
      .get<ApiResponse<{ logs: AgentLog[]; stats: AgentStats }>>("/dashboard/agents/logs", {
        params: { agent_name: agentName, status, hours, limit },
      })
      .then((r) => r.data.data),

  recordAgentLog: (log: Omit<AgentLog, "id" | "created_time">) =>
    api.post<ApiResponse<{ log_id: string }>>("/dashboard/agents/logs", log),

  getAlerts: (unresolvedOnly: boolean = true, alertLevel?: string, limit: number = 20) =>
    api
      .get<
        ApiResponse<{
          alerts: AlertEvent[];
          summary: { total_unresolved: number; by_level: Record<string, number>; status: string };
        }>
      >("/dashboard/alerts", {
        params: { unresolved_only: unresolvedOnly, alert_level: alertLevel, limit },
      })
      .then((r) => r.data.data),

  checkAlerts: () =>
    api
      .post<ApiResponse<{ triggered_count: number; alerts: any[] }>>("/dashboard/alerts/check")
      .then((r) => r.data.data),

  getAlertRules: (enabledOnly: boolean = false) =>
    api
      .get<ApiResponse<{ rules: any[]; total: number }>>("/dashboard/alerts/rules", {
        params: { enabled_only: enabledOnly },
      })
      .then((r) => r.data.data.rules),

  getTasks: (status?: string, priority?: string, limit: number = 50) =>
    api
      .get<ApiResponse<{ tasks: StrategyTask[]; total: number }>>("/dashboard/tasks", {
        params: { status, priority, limit },
      })
      .then((r) => r.data.data.tasks),

  updateTask: (taskId: string, status: string) =>
    api.put<ApiResponse<{ task_id: string; status: string }>>(`/dashboard/tasks/${taskId}`, {
      status,
    }),

  // ==================== Growth API ====================

  generatePlan: (params: {
    trigger_source?: string;
    trigger_query: string;
    insight_type?: string;
    insight_data?: any;
  }) =>
    api
      .post<ApiResponse<any>>("/growth/plan", params)
      .then((r) => r.data.data),

  getPlans: (status?: string, limit: number = 20) =>
    api
      .get<ApiResponse<{ plans: any[]; total: number }>>("/growth/plans", {
        params: { status, limit },
      })
      .then((r) => r.data.data),

  executePlan: (planId: string) =>
    api
      .post<ApiResponse<any>>(`/growth/plan/${planId}/execute`)
      .then((r) => r.data.data),

  evaluatePlan: (planId: string) =>
    api
      .post<ApiResponse<any>>(`/growth/plan/${planId}/evaluate`)
      .then((r) => r.data.data),

  approveTask: (taskId: string, approver: string, decision: string, comment?: string) =>
    api
      .post<ApiResponse<any>>(`/growth/task/${taskId}/approve`, {
        approver,
        decision,
        comment,
      })
      .then((r) => r.data.data),

  getAgentTasks: (planId?: string, status?: string, agentName?: string, limit: number = 50) =>
    api
      .get<ApiResponse<{ tasks: any[]; total: number }>>("/growth/tasks", {
        params: { plan_id: planId, status, agent_name: agentName, limit },
      })
      .then((r) => r.data.data),

  getExperiments: (status?: string, limit: number = 20) =>
    api
      .get<ApiResponse<{ experiments: any[]; total: number }>>("/growth/experiments", {
        params: { status, limit },
      })
      .then((r) => r.data.data),

  createExperiment: (params: any) =>
    api
      .post<ApiResponse<any>>("/growth/experiment/create", params)
      .then((r) => r.data.data),

  getStrategyMemory: (query?: string, strategyType?: string, outcome?: string, limit: number = 10) =>
    api
      .get<ApiResponse<{ memories: any[]; total: number }>>("/growth/strategy/memory", {
        params: { query, strategy_type: strategyType, outcome, limit },
      })
      .then((r) => r.data.data),

  getPendingApprovals: () =>
    api
      .get<ApiResponse<{ approvals: any[]; total: number }>>("/growth/approvals/pending")
      .then((r) => r.data.data),
};