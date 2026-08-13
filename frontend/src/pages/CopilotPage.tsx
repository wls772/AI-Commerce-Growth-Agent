import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Card,
  Input,
  Button,
  List,
  Avatar,
  Tag,
  Space,
  Dropdown,
  Empty,
  Spin,
  message,
  Tooltip,
  Divider,
} from 'antd';
import {
  RobotOutlined,
  UserOutlined,
  SendOutlined,
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  CopyOutlined,
  ThunderboltOutlined,
  LoadingOutlined,
  SolutionOutlined,
  BulbOutlined,
} from '@ant-design/icons';
import {
  createSession,
  listSessions,
  getMessages,
  deleteSession,
  renameSession,
  streamChat,
  getQuickQuestions,
  ChatSession,
  ChatMessage,
} from '../api/copilotApi';

const { TextArea } = Input;

const CopilotPage: React.FC = () => {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [agentStatus, setAgentStatus] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [renameMode, setRenameMode] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState('');

  const quickQuestions = getQuickQuestions();

  // 加载会话列表
  const loadSessions = useCallback(async () => {
    try {
      const data = await listSessions();
      setSessions(data);
    } catch {
      // 静默处理
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  // 切换会话
  const handleSwitchSession = async (session: ChatSession) => {
    setCurrentSession(session);
    try {
      const msgs = await getMessages(session.id);
      setMessages(msgs);
    } catch {
      setMessages([]);
    }
  };

  // 创建新会话
  const handleNewSession = async () => {
    try {
      const session = await createSession();
      setCurrentSession(session);
      setMessages([]);
      setAgentStatus([]);
      loadSessions();
    } catch (err: any) {
      message.error('创建会话失败');
    }
  };

  // 删除会话
  const handleDeleteSession = async (sessionId: string, e?: React.MouseEvent) => {
    e?.stopPropagation();
    try {
      await deleteSession(sessionId);
      if (currentSession?.id === sessionId) {
        setCurrentSession(null);
        setMessages([]);
      }
      loadSessions();
      message.success('会话已删除');
    } catch {
      message.error('删除失败');
    }
  };

  // 重命名会话
  const handleRenameSession = async (sessionId: string) => {
    if (!renameValue.trim()) {
      setRenameMode(null);
      return;
    }
    try {
      await renameSession(sessionId, renameValue.trim());
      setRenameMode(null);
      setRenameValue('');
      loadSessions();
    } catch {
      setRenameMode(null);
      message.error('重命名失败');
    }
  };

  // 滚动到底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, agentStatus]);

  // 发送消息
  const handleSend = async () => {
    const query = inputValue.trim();
    if (!query || streaming) return;

    let sessionId = currentSession?.id;
    
    // 如果没有会话，先创建一个
    if (!sessionId) {
      try {
        const session = await createSession();
        setCurrentSession(session);
        sessionId = session.id;
        loadSessions();
      } catch {
        message.error('创建会话失败');
        return;
      }
    }

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: query,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInputValue('');
    setStreaming(true);
    setAgentStatus([]);

    try {
      // 添加 assistant 占位消息
      const assistantMsgId = 'assistant_' + Date.now();
      setMessages((prev) => [
        ...prev,
        { id: assistantMsgId, role: 'assistant', content: '', created_at: new Date().toISOString() },
      ]);

      for await (const event of streamChat(query, sessionId)) {
        const data = event.data;
        const type = event.type;

        if (type === 'agent_start') {
          const agentName = data.agent || 'Agent';
          setAgentStatus((prev) => [...prev, `${agentName} 正在分析...`]);
        } else if (type === 'agent_end') {
          const agentName = data.agent || 'Agent';
          setAgentStatus((prev) => prev.filter((s) => !s.includes(agentName)));
        } else if (type === 'thinking') {
          setAgentStatus((prev) => [...prev, data.message || '正在思考...']);
        } else if (type === 'token' || type === 'message') {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: m.content + (data.content || data.token || '') }
                : m
            )
          );
        } else if (type === 'error') {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: m.content + `\n\n⚠️ ${data.message || '发生错误'}` }
                : m
            )
          );
        } else if (type === 'done') {
          break;
        }
      }

      // 加载更新后的会话和消息
      loadSessions();
      if (sessionId) {
        const msgs = await getMessages(sessionId);
        setMessages(msgs);
      }
    } catch (err: any) {
      message.error('对话失败: ' + (err.message || '未知错误'));
    } finally {
      setStreaming(false);
      setAgentStatus([]);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCopyMessage = (content: string) => {
    navigator.clipboard.writeText(content).then(() => {
      message.success('已复制');
    });
  };

  const formatTime = (timeStr: string) => {
    try {
      const d = new Date(timeStr);
      return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  };

  return (
    <div style={{ display: 'flex', gap: 16, height: '100%', minHeight: 0 }}>
      {/* 左侧会话列表 */}
      <Card
        size="small"
        style={{ width: 240, flexShrink: 0, overflow: 'hidden', height: '100%' }}
        bodyStyle={{ padding: 12, height: '100%', display: 'flex', flexDirection: 'column' }}
      >
        <Button
          type="primary"
          icon={<PlusOutlined />}
          block
          onClick={handleNewSession}
          style={{ marginBottom: 12 }}
        >
          新会话
        </Button>
        
        <div style={{ flex: 1, overflow: 'auto' }}>
          {sessions.length === 0 ? (
            <Empty description="暂无会话" image={Empty.PRESENTED_IMAGE_SIMPLE} />
          ) : (
            <List
              size="small"
              dataSource={sessions}
              renderItem={(session) => {
                const isActive = currentSession?.id === session.id;
                return (
                  <List.Item
                    onClick={() => handleSwitchSession(session)}
                    style={{
                      cursor: 'pointer',
                      background: isActive ? '#e6f4ff' : 'transparent',
                      borderRadius: 6,
                      padding: '8px 12px',
                      border: isActive ? '1px solid #1677ff' : '1px solid transparent',
                      marginBottom: 4,
                      transition: 'all 0.2s',
                    }}
                    onMouseEnter={(e) => {
                      if (!isActive) (e.currentTarget as HTMLElement).style.background = '#f5f5f5';
                    }}
                    onMouseLeave={(e) => {
                      if (!isActive) (e.currentTarget as HTMLElement).style.background = 'transparent';
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', width: '100%' }}>
                      <RobotOutlined style={{ color: '#1677ff', marginRight: 8 }} />
                      <div style={{ flex: 1, overflow: 'hidden' }}>
                        {renameMode === session.id ? (
                          <Input
                            size="small"
                            value={renameValue}
                            onChange={(e) => setRenameValue(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleRenameSession(session.id)}
                            onBlur={() => handleRenameSession(session.id)}
                            autoFocus
                            onClick={(e) => e.stopPropagation()}
                          />
                        ) : (
                          <span
                            style={{
                              fontSize: 13,
                              whiteSpace: 'nowrap',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                            }}
                          >
                            {session.title || '新会话'}
                          </span>
                        )}
                        <div style={{ fontSize: 11, color: '#999' }}>
                          {formatTime(session.updated_at)}
                        </div>
                      </div>
                      <Space size={4} onClick={(e) => e.stopPropagation()}>
                        <Button
                          size="small"
                          type="text"
                          icon={<EditOutlined />}
                          onClick={() => { setRenameMode(session.id); setRenameValue(session.title); }}
                        />
                        <Button
                          size="small"
                          type="text"
                          danger
                          icon={<DeleteOutlined />}
                          onClick={(e) => handleDeleteSession(session.id, e)}
                        />
                      </Space>
                    </div>
                  </List.Item>
                );
              }}
            />
          )}
        </div>
      </Card>

      {/* 右侧对话区域 */}
      <Card
        style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', height: '100%', minWidth: 0 }}
        bodyStyle={{ padding: 0, flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}
      >
        {/* 消息区域 */}
        <div
          style={{
            flex: 1,
            minHeight: 0,
            overflow: 'auto',
            padding: 24,
            background: '#fafafa',
          }}
        >
          {messages.length === 0 && !currentSession ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
              <Avatar
                size={64}
                icon={<RobotOutlined />}
                style={{ backgroundColor: '#1677ff', marginBottom: 16 }}
              />
              <h2 style={{ margin: 0, color: '#333' }}>AI 运营专家 Copilot</h2>
              <p style={{ color: '#666', marginBottom: 24 }}>
                我可以帮你分析业务数据、生成增长策略、监控运营指标
              </p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, justifyContent: 'center', maxWidth: 500 }}>
                {quickQuestions.map((q) => (
                  <Tag
                    key={q}
                    color="blue"
                    style={{
                      cursor: 'pointer',
                      padding: '6px 12px',
                      fontSize: 13,
                      borderRadius: 16,
                    }}
                    onClick={() => setInputValue(q)}
                  >
                    {q}
                  </Tag>
                ))}
              </div>
            </div>
          ) : (
            <div style={{ maxWidth: 800, margin: '0 auto' }}>
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  style={{
                    display: 'flex',
                    justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                    marginBottom: 16,
                  }}
                >
                  <div style={{ maxWidth: '75%' }}>
                    {msg.role === 'assistant' && (
                      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8, marginBottom: 4 }}>
                        <Avatar size="small" icon={<RobotOutlined />} style={{ backgroundColor: '#52c41a' }} />
                        {msg.agent_name && (
                          <Tag color="green" style={{ fontSize: 12 }}>{msg.agent_name}</Tag>
                        )}
                      </div>
                    )}
                    {msg.role === 'user' && (
                      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 4 }}>
                        <Avatar size="small" icon={<UserOutlined />} style={{ backgroundColor: '#1677ff' }} />
                      </div>
                    )}
                    <div
                      style={{
                        background: msg.role === 'user' ? '#1677ff' : '#fff',
                        color: msg.role === 'user' ? '#fff' : '#333',
                        padding: '10px 14px',
                        borderRadius: 12,
                        borderTopRightRadius: msg.role === 'user' ? 4 : 12,
                        borderTopLeftRadius: msg.role === 'user' ? 12 : 4,
                        boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word',
                        fontSize: 14,
                        lineHeight: 1.6,
                      }}
                    >
                      {msg.content || (
                        <span style={{ display: 'inline-block', width: 20, height: 16, background: '#ddd', borderRadius: 2 }} />
                      )}
                    </div>
                    {msg.role === 'assistant' && msg.content && (
                      <Tooltip title="复制">
                        <Button
                          size="small"
                          type="text"
                          icon={<CopyOutlined />}
                          style={{ marginTop: 4 }}
                          onClick={() => handleCopyMessage(msg.content)}
                        />
                      </Tooltip>
                    )}
                  </div>
                </div>
              ))}

              {/* Agent 状态指示器 */}
              {agentStatus.length > 0 && (
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'flex-start',
                    marginBottom: 16,
                  }}
                >
                  <div
                    style={{
                      background: '#e6f4ff',
                      border: '1px solid #91caff',
                      borderRadius: 8,
                      padding: '8px 12px',
                      fontSize: 13,
                      color: '#1677ff',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 8,
                    }}
                  >
                    <LoadingOutlined spin />
                    <span>{agentStatus[agentStatus.length - 1]}</span>
                  </div>
                </div>
              )}
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div
          style={{
            padding: '10px 16px',
            borderTop: '1px solid #f0f0f0',
            background: '#fff',
            flexShrink: 0,
          }}
        >
          <div style={{ maxWidth: 800, margin: '0 auto' }}>
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyPress}
              placeholder="输入你的问题，例如：分析最近销量下降原因..."
              autoSize={{ minRows: 1, maxRows: 4 }}
              disabled={streaming}
              style={{ marginBottom: 8 }}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: 12, color: '#999' }}>
                {streaming ? (
                  <span><LoadingOutlined /> AI 正在思考...</span>
                ) : (
                  <span>按 Enter 发送，Shift+Enter 换行</span>
                )}
              </div>
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={handleSend}
                disabled={!inputValue.trim() || streaming}
                loading={streaming}
              >
                发送
              </Button>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
};

export default CopilotPage;
