/**
 * Copilot API 服务
 */

const API_BASE = '/api';

// ==================== Copilot 对话 ====================

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  agent_name?: string;
  created_at?: string;
}

export interface ChatSession {
  id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export async function createSession(userId = 'anonymous'): Promise<ChatSession> {
  const res = await fetch(`${API_BASE}/copilot/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId }),
  });
  const data = await res.json();
  return data.data;
}

export async function listSessions(userId = 'anonymous'): Promise<ChatSession[]> {
  const res = await fetch(`${API_BASE}/copilot/sessions?user_id=${userId}`);
  const data = await res.json();
  return data.data;
}

export async function getMessages(sessionId: string): Promise<ChatMessage[]> {
  const res = await fetch(`${API_BASE}/copilot/sessions/${sessionId}/messages`);
  const data = await res.json();
  return data.data;
}

export async function deleteSession(sessionId: string): Promise<void> {
  await fetch(`${API_BASE}/copilot/sessions/${sessionId}`, {
    method: 'DELETE',
  });
}

export async function renameSession(sessionId: string, title: string): Promise<void> {
  await fetch(`${API_BASE}/copilot/sessions/${sessionId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title }),
  });
}

export async function* streamChat(
  userQuery: string,
  sessionId?: string,
  userId = 'anonymous'
): AsyncGenerator<{ type: string; data: any }> {
  const response = await fetch(`${API_BASE}/copilot/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      user_query: userQuery,
      session_id: sessionId,
      user_id: userId,
    }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const dataStr = line.slice(6);
        if (dataStr === '[DONE]') {
          yield { type: 'done', data: null };
        } else {
          try {
            const parsed = JSON.parse(dataStr);
            yield { type: parsed.type || 'message', data: parsed };
          } catch {
            // SSE format
            const eventLine = line.startsWith('event: ') ? line.slice(7) : 'message';
            yield { type: eventLine, data: { content: dataStr } };
          }
        }
      }
    }
  }
}

export function getQuickQuestions(): string[] {
  return [
    '分析最近销量下降原因',
    '对比竞品价格策略',
    '优化投放广告ROI',
    '用户流失分析',
    '爆款商品特征分析',
    '制定下月增长计划',
  ];
}

// ==================== 数据中心 ====================

export interface UploadResult {
  import_id: string;
  file_name: string;
  file_size: number;
  sheets: Array<{ name: string; rows: number; columns: number }>;
  preview: Array<{ column: string; samples: string[]; dtype: string; null_count?: number; null_pct?: number }>;
  detected_types: Array<{ data_type: string; name: string; score: number }>;
  auto_mapping: any;
  recommended_type: string;
}

export async function uploadExcel(file: File): Promise<UploadResult> {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/data-center/upload`, {
    method: 'POST',
    body: formData,
  });
  const data = await res.json();
  return data.data;
}

export async function mapFields(importId: string, dataType: string, mappings: any[]): Promise<any> {
  const res = await fetch(`${API_BASE}/data-center/map-fields`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ import_id: importId, data_type: dataType, mappings }),
  });
  const data = await res.json();
  return data.data;
}

export async function importData(importId: string, dataType: string, autoTrigger = true): Promise<any> {
  const res = await fetch(`${API_BASE}/data-center/import`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ import_id: importId, data_type: dataType, auto_trigger_analysis: autoTrigger }),
  });
  const data = await res.json();
  return data.data;
}

export async function listImports(status?: string): Promise<any[]> {
  const url = status ? `${API_BASE}/data-center/imports?status=${status}` : `${API_BASE}/data-center/imports`;
  const res = await fetch(url);
  const data = await res.json();
  return data.data;
}

export async function analyzeImport(importId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/data-center/analyze/${importId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `分析失败 (${res.status})`);
  }
  const data = await res.json();
  return data.data;
}

export async function getAnalyzeResult(importId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/data-center/analyze/${importId}/result`);
  const data = await res.json();
  return data.data;
}

// ==================== 模型中心 ====================

export interface ModelConfig {
  id: string;
  name: string;
  provider: string;
  model_name: string;
  api_key?: string;
  base_url: string;
  temperature: number;
  max_tokens: number;
  is_default: number;
  status: string;
}

export async function listModels(): Promise<ModelConfig[]> {
  const res = await fetch(`${API_BASE}/model-center/models`);
  const data = await res.json();
  return data.data;
}

export async function createModel(config: Omit<ModelConfig, 'id' | 'is_default' | 'status'>): Promise<any> {
  const res = await fetch(`${API_BASE}/model-center/models`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `创建失败 (${res.status})`);
  }
  const data = await res.json();
  if (data.code !== 0) {
    throw new Error(data.message || '创建失败');
  }
  return data.data;
}

export async function updateModel(id: string, updates: Partial<ModelConfig>): Promise<void> {
  const res = await fetch(`${API_BASE}/model-center/models/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(updates),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `更新失败 (${res.status})`);
  }
  const data = await res.json();
  if (data.code !== 0) {
    throw new Error(data.message || '更新失败');
  }
}

export async function deleteModel(id: string): Promise<void> {
  await fetch(`${API_BASE}/model-center/models/${id}`, { method: 'DELETE' });
}

export async function setDefaultModel(id: string): Promise<void> {
  await fetch(`${API_BASE}/model-center/models/${id}/set-default`, { method: 'POST' });
}

export async function testModelConnection(id: string): Promise<any> {
  const res = await fetch(`${API_BASE}/model-center/models/${id}/test`, { method: 'POST' });
  const data = await res.json();
  return data.data;
}

export async function listProviders(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/model-center/providers`);
  const data = await res.json();
  return data.data;
}

export async function getServiceStatus(): Promise<any> {
  const res = await fetch(`${API_BASE}/model-center/service-status`);
  const json = await res.json();
  return json.data || json;
}

// ==================== 知识库 ====================

export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  document_count: number;
  created_at: string;
}

export interface KnowledgeDocument {
  id: string;
  kb_id: string;
  file_name: string;
  file_type: string;
  chunk_count: number;
  status: string;
  created_at: string;
}

export async function listKnowledgeBases(): Promise<KnowledgeBase[]> {
  const res = await fetch(`${API_BASE}/knowledge/bases`);
  const data = await res.json();
  return data.data;
}

export async function createKnowledgeBase(name: string, description = ''): Promise<any> {
  const res = await fetch(`${API_BASE}/knowledge/bases`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, description }),
  });
  const data = await res.json();
  return data.data;
}

export async function deleteKnowledgeBase(kbId: string): Promise<void> {
  await fetch(`${API_BASE}/knowledge/bases/${kbId}`, { method: 'DELETE' });
}

export async function uploadKnowledgeDoc(kbId: string, file: File): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/knowledge/bases/${kbId}/documents/upload`, {
    method: 'POST',
    body: formData,
  });
  const data = await res.json();
  return data.data;
}

export async function listKnowledgeDocs(kbId: string): Promise<KnowledgeDocument[]> {
  const res = await fetch(`${API_BASE}/knowledge/bases/${kbId}/documents`);
  const data = await res.json();
  return data.data;
}

export async function searchKnowledge(kbId: string, query: string, topK = 5): Promise<any> {
  const res = await fetch(`${API_BASE}/knowledge/bases/${kbId}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, top_k: topK }),
  });
  const data = await res.json();
  return data.data;
}
