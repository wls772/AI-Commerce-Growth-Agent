/**
 * 企业级 API 客户端
 * 扩展 dashboardApi.ts，添加认证和企业级功能
 */

import axios from "axios";

const API_BASE = "/api";

// 创建带 Token 的 axios 实例
const enterpriseApi = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

// 请求拦截器 - 添加 Authorization header
enterpriseApi.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截器 - 处理 401
enterpriseApi.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("access_token");
      localStorage.removeItem("user_info");
      if (window.location.hash !== "#/login") {
        window.location.hash = "#/login";
      }
    }
    return Promise.reject(error);
  }
);

export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
  timestamp?: string;
}

// ==================== 认证相关 ====================

export const authApi = {
  login: (username: string, password: string) =>
    enterpriseApi
      .post<ApiResponse<any>>("/auth/login", { username, password })
      .then((r) => {
        const data = r.data.data;
        if (data?.access_token) {
          localStorage.setItem("access_token", data.access_token);
          localStorage.setItem("refresh_token", data.refresh_token);
          localStorage.setItem("user_info", JSON.stringify(data.user));
        }
        return data;
      }),

  logout: () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user_info");
  },

  refreshToken: (refreshToken: string) =>
    enterpriseApi
      .post<ApiResponse<any>>("/auth/refresh", { refresh_token: refreshToken })
      .then((r) => r.data.data),

  getCurrentUser: () =>
    enterpriseApi
      .get<ApiResponse<any>>("/auth/me")
      .then((r) => r.data.data),

  changePassword: (oldPassword: string, newPassword: string) =>
    enterpriseApi
      .post<ApiResponse<any>>("/auth/change-password", {
        old_password: oldPassword,
        new_password: newPassword,
      })
      .then((r) => r.data.data),
};

// ==================== 用户管理 ====================

export const userApi = {
  list: (tenant_id?: string, role?: string, status?: string) =>
    enterpriseApi
      .get<ApiResponse<any>>("/auth/users", { params: { tenant_id, role, status } })
      .then((r) => r.data.data),

  create: (user: {
    username: string;
    password: string;
    role: string;
    real_name?: string;
    email?: string;
    tenant_id?: string;
  }) =>
    enterpriseApi
      .post<ApiResponse<any>>("/auth/users", user)
      .then((r) => r.data.data),

  update: (userId: string, data: any) =>
    enterpriseApi
      .put<ApiResponse<any>>(`/auth/users/${userId}`, data)
      .then((r) => r.data.data),

  remove: (userId: string) =>
    enterpriseApi
      .delete<ApiResponse<any>>(`/auth/users/${userId}`)
      .then((r) => r.data.data),
};

// ==================== 角色权限 ====================

export const roleApi = {
  listRoles: () =>
    enterpriseApi
      .get<ApiResponse<any>>("/auth/roles")
      .then((r) => r.data.data.roles),

  listPermissions: () =>
    enterpriseApi
      .get<ApiResponse<any>>("/auth/permissions")
      .then((r) => r.data.data.permissions),

  updateRolePermissions: (roleName: string, permissionCodes: string[]) =>
    enterpriseApi
      .put<ApiResponse<any>>(`/auth/roles/${roleName}/permissions`, {
        permission_codes: permissionCodes,
      })
      .then((r) => r.data.data),
};

// ==================== 租户管理 ====================

export const tenantApi = {
  list: () =>
    enterpriseApi
      .get<ApiResponse<any>>("/auth/tenants")
      .then((r) => r.data.data.tenants),

  create: (name: string, description?: string) =>
    enterpriseApi
      .post<ApiResponse<any>>("/auth/tenants", { name, description })
      .then((r) => r.data.data),

  get: (tenantId: string) =>
    enterpriseApi
      .get<ApiResponse<any>>(`/auth/tenants/${tenantId}`)
      .then((r) => r.data.data),
};

// ==================== Agent Trace ====================

export const traceApi = {
  list: (params?: { agent_name?: string; status?: string; limit?: number }) =>
    enterpriseApi
      .get<ApiResponse<any>>("/agents/traces", { params })
      .then((r) => r.data.data),

  getStats: (startDate?: string, endDate?: string) =>
    enterpriseApi
      .get<ApiResponse<any>>("/agents/traces/stats", {
        params: { start_date: startDate, end_date: endDate },
      })
      .then((r) => r.data.data),

  getById: (traceId: string) =>
    enterpriseApi
      .get<ApiResponse<any>>(`/agents/traces/${traceId}`)
      .then((r) => r.data.data),
};

// ==================== LLM 成本 ====================

export const llmApi = {
  list: (params?: { model_name?: string; start_date?: string; end_date?: string; limit?: number }) =>
    enterpriseApi
      .get<ApiResponse<any>>("/llm/usage", { params })
      .then((r) => r.data.data),

  getSummary: (startDate?: string, endDate?: string) =>
    enterpriseApi
      .get<ApiResponse<any>>("/llm/usage/summary", {
        params: { start_date: startDate, end_date: endDate },
      })
      .then((r) => r.data.data),
};

// ==================== Prompt 管理 ====================

export const promptApi = {
  list: (agentName?: string, includeHistory: boolean = true) =>
    enterpriseApi
      .get<ApiResponse<any>>("/prompts", { params: { agent_name: agentName, include_history: includeHistory } })
      .then((r) => r.data.data),

  getCurrent: (agentName: string) =>
    enterpriseApi
      .get<ApiResponse<any>>(`/prompts/current/${agentName}`)
      .then((r) => r.data.data),

  create: (prompt: { agent_name: string; template: string; version?: string; description?: string; variables?: string[] }) =>
    enterpriseApi
      .post<ApiResponse<any>>("/prompts", prompt)
      .then((r) => r.data.data),

  update: (promptId: string, data: { template?: string; description?: string }) =>
    enterpriseApi
      .put<ApiResponse<any>>(`/prompts/${promptId}`, data)
      .then((r) => r.data.data),

  rollback: (promptId: string) =>
    enterpriseApi
      .post<ApiResponse<any>>(`/prompts/${promptId}/rollback`)
      .then((r) => r.data.data),

  remove: (promptId: string) =>
    enterpriseApi
      .delete<ApiResponse<any>>(`/prompts/${promptId}`)
      .then((r) => r.data.data),
};

// ==================== Evaluation ====================

export const evaluationApi = {
  list: (params?: { agent_name?: string; scoring_type?: string; start_date?: string; end_date?: string }) =>
    enterpriseApi
      .get<ApiResponse<any>>("/evaluations", { params })
      .then((r) => r.data.data),

  getStats: (agentName?: string) =>
    enterpriseApi
      .get<ApiResponse<any>>("/evaluations/stats", { params: { agent_name: agentName } })
      .then((r) => r.data.data),

  create: (evaluation: {
    agent_name: string;
    input_text?: string;
    output_text?: string;
    score: number;
    scoring_type?: string;
    feedback?: string;
    trace_id?: string;
  }) =>
    enterpriseApi
      .post<ApiResponse<any>>("/evaluations", evaluation)
      .then((r) => r.data.data),
};

// ==================== 审计日志 ====================

export const auditApi = {
  list: (params?: { user_id?: string; action?: string; start_date?: string; end_date?: string }) =>
    enterpriseApi
      .get<ApiResponse<any>>("/auth/audit-logs", { params })
      .then((r) => r.data.data),
};

// 导出默认用户信息获取函数
export const getStoredUser = () => {
  const userStr = localStorage.getItem("user_info");
  return userStr ? JSON.parse(userStr) : null;
};

export const isAuthenticated = () => {
  return !!localStorage.getItem("access_token");
};
