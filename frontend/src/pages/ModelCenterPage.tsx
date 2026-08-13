import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Form,
  Input,
  Select,
  InputNumber,
  Tag,
  Space,
  Modal,
  message,
  Switch,
  Empty,
  Tooltip,
  Descriptions,
  Statistic,
  Alert,
  Row,
  Col,
  Typography,
} from 'antd';
const { Text } = Typography;
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  ApiOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  SettingOutlined,
  ThunderboltOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import {
  listModels,
  createModel,
  updateModel,
  deleteModel,
  setDefaultModel,
  testModelConnection,
  listProviders,
  getServiceStatus,
  ModelConfig,
} from '../api/copilotApi';

const ModelCenterPage: React.FC = () => {
  const [models, setModels] = useState<ModelConfig[]>([]);
  const [providers, setProviders] = useState<any[]>([]);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingModel, setEditingModel] = useState<ModelConfig | null>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [serviceStatus, setServiceStatus] = useState<any>(null);
  const [form] = Form.useForm();
  const watchedProvider = Form.useWatch('provider', form);

  const loadData = async () => {
    setLoading(true);
    try {
      const [modelsData, providersData, statusData] = await Promise.all([
        listModels(),
        listProviders(),
        getServiceStatus(),
      ]);
      setModels(modelsData);
      setProviders(providersData);
      setServiceStatus(statusData);
    } catch {
      message.error('加载失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleAdd = () => {
    setEditingModel(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (model: ModelConfig) => {
    setEditingModel(model);
    form.resetFields();
    form.setFieldsValue({
      name: model.name,
      provider: model.provider,
      model_name: model.model_name,
      api_key: '',
      base_url: model.base_url,
      temperature: model.temperature,
      max_tokens: model.max_tokens,
    });
    setModalVisible(true);
  };

  const handleDelete = async (id: string) => {
    Modal.confirm({
      title: '确认删除',
      content: '确定要删除这个模型配置吗？',
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await deleteModel(id);
          message.success('删除成功');
          loadData();
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  const handleSetDefault = async (id: string) => {
    try {
      await setDefaultModel(id);
      message.success('已设为默认');
      loadData();
    } catch {
      message.error('设置失败');
    }
  };

  const handleTest = async (id: string) => {
    setTestingId(id);
    setTestResult(null);
    try {
      const result = await testModelConnection(id);
      setTestResult(result);
    } catch {
      message.error('测试失败');
    } finally {
      setTestingId(null);
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      console.log('[ModelCenter] Form values:', {
        ...values,
        api_key: values.api_key ? `<key length=${values.api_key.length}>` : '<empty>',
      });
      if (editingModel) {
        if (!values.api_key) {
          delete values.api_key;
        }
        console.log('[ModelCenter] Sending update, key present:', !!values.api_key);
        await updateModel(editingModel.id, values);
        message.success('更新成功');
      } else {
        await createModel(values);
        message.success('创建成功');
      }
      setModalVisible(false);
      loadData();
    } catch (err: any) {
      console.error('[ModelCenter] Submit error:', err);
      if (err?.errorFields) {
        message.error('请检查表单填写是否完整');
      } else {
        message.error(err?.message || '操作失败，请重试');
      }
    }
  };

  const getProviderModels = (provider: string) => {
    const p = providers.find((p) => p.provider === provider);
    return p?.supported_models || [];
  };

  const getDefaultBaseUrl = (provider: string) => {
    const p = providers.find((p) => p.provider === provider);
    return p?.default_base_url || '';
  };

  const columns = [
    {
      title: '模型名称',
      dataIndex: 'name',
      key: 'name',
      render: (text: string, record: ModelConfig) => (
        <Space>
          {record.is_default ? <Tag color="gold">默认</Tag> : null}
          <span style={{ fontWeight: 500 }}>{text}</span>
        </Space>
      ),
    },
    {
      title: '提供商',
      dataIndex: 'provider',
      key: 'provider',
      render: (text: string) => {
        const p = providers.find((p) => p.provider === text);
        return <Tag color="blue">{p?.name || text}</Tag>;
      },
    },
    { title: '模型标识', dataIndex: 'model_name', key: 'model_name' },
    {
      title: 'API Key',
      dataIndex: 'api_key',
      key: 'api_key',
      render: (text: string) => <code style={{ color: '#666' }}>{text || '未配置'}</code>,
    },
    {
      title: 'Temperature',
      dataIndex: 'temperature',
      key: 'temperature',
      render: (val: number) => val?.toFixed(1),
    },
    { title: 'Max Tokens', dataIndex: 'max_tokens', key: 'max_tokens' },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: ModelConfig) => (
        <Space>
          <Tooltip title="测试连接">
            <Button
              size="small"
              icon={<ApiOutlined />}
              loading={testingId === record.id}
              onClick={() => handleTest(record.id)}
            >
              测试
            </Button>
          </Tooltip>
          {!record.is_default && (
            <Button size="small" onClick={() => handleSetDefault(record.id)}>
              设为默认
            </Button>
          )}
          <Button size="small" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Button size="small" danger icon={<DeleteOutlined />} onClick={() => handleDelete(record.id)}>
            删除
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      {/* 服务状态提示 */}
      {serviceStatus && (
        <Card style={{ marginBottom: 16 }}>
          <Row gutter={16} align="middle">
            <Col span={12}>
              <Space direction="vertical" size={4}>
                <Space>
                  <span style={{ fontWeight: 500 }}>LLM 服务状态：</span>
                  {serviceStatus.llm_available ? (
                    <Tag color="green" icon={<CheckCircleOutlined />}>
                      已连接 - {serviceStatus.model}
                    </Tag>
                  ) : (
                    <Tag color="orange" icon={<CloseCircleOutlined />}>
                      模板模式（API Key 无效或未配置）
                    </Tag>
                  )}
                </Space>
                <Space size={8}>
                  <Text type="secondary">配置来源：</Text>
                  <Tag color={serviceStatus.source === 'model_center' ? 'blue' : 'default'}>
                    {serviceStatus.source === 'model_center' ? '模型中心' : '环境变量'}
                  </Tag>
                  {serviceStatus.provider && (
                    <>
                      <Text type="secondary">提供商：</Text>
                      <Tag>{serviceStatus.provider}</Tag>
                    </>
                  )}
                </Space>
              </Space>
            </Col>
            <Col span={12} style={{ textAlign: 'right' }}>
              <Space>
                <Button
                  type="primary"
                  onClick={async () => {
                    try {
                      await fetch('/api/model-center/reload', { method: 'POST' });
                      message.success('配置已重载');
                      loadData();
                    } catch {
                      message.error('重载失败');
                    }
                  }}
                >
                  重载配置
                </Button>
                {!serviceStatus.llm_available && models.length > 0 && (
                  <Button
                    onClick={() => {
                      const defaultModel = models.find(m => m.is_default) || models[0];
                      if (defaultModel) {
                        handleTest(defaultModel.id);
                      }
                    }}
                  >
                    测试默认模型
                  </Button>
                )}
              </Space>
            </Col>
          </Row>
        </Card>
      )}

      {/* 测试结果 Modal */}
      <Modal
        title="连接测试结果"
        open={!!testResult}
        onCancel={() => setTestResult(null)}
        footer={[<Button key="close" onClick={() => setTestResult(null)}>关闭</Button>]}
      >
        {testResult && (
          <Descriptions column={1}>
            <Descriptions.Item label="连接状态">
              {testResult.connected ? (
                <Tag color="green"><CheckCircleOutlined /> 连接成功</Tag>
              ) : (
                <Tag color="red"><CloseCircleOutlined /> 连接失败</Tag>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="延迟">
              {testResult.latency_ms} ms
            </Descriptions.Item>
            <Descriptions.Item label="模型">
              {testResult.model}
            </Descriptions.Item>
            {testResult.message && (
              <Descriptions.Item label="响应">
                <code>{testResult.message}</code>
              </Descriptions.Item>
            )}
            {testResult.error && (
              <Descriptions.Item label="错误信息">
                <Alert type="error" message={testResult.error} />
              </Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Modal>

      <Card
        title={
          <Space>
            <SettingOutlined />
            模型配置管理
          </Space>
        }
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadData}>刷新</Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
              新增模型
            </Button>
          </Space>
        }
      >
        {models.length === 0 ? (
          <Empty description="暂无模型配置，点击右上角新增" />
        ) : (
          <Table
            dataSource={models}
            columns={columns}
            rowKey="id"
            loading={loading}
            pagination={false}
          />
        )}
      </Card>

      {/* 新增/编辑 Modal */}
      <Modal
        title={editingModel ? '编辑模型配置' : '新增模型配置'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={handleSubmit}
        okText="保存"
        cancelText="取消"
        width={600}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="模型名称"
            rules={[{ required: true, message: '请输入模型名称' }]}
          >
            <Input placeholder="如：生产环境-DeepSeek" />
          </Form.Item>

          <Form.Item
            name="provider"
            label="提供商"
            rules={[{ required: true, message: '请选择提供商' }]}
          >
            <Select
              placeholder="选择 AI 提供商"
              onChange={(value) => {
                const baseUrl = getDefaultBaseUrl(value);
                if (baseUrl) {
                  form.setFieldsValue({ base_url: baseUrl });
                }
                form.setFieldsValue({ model_name: undefined });
              }}
            >
              {providers.map((p) => (
                <Select.Option key={p.provider} value={p.provider}>
                  {p.name}
                </Select.Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="model_name"
            label="模型标识"
            rules={[{ required: true, message: '请输入或选择模型标识' }]}
          >
            <Select
              placeholder="选择模型"
              mode={getProviderModels(watchedProvider)?.length ? undefined : 'tags'}
              style={{ width: '100%' }}
            >
              {getProviderModels(watchedProvider)?.map((m: string) => (
                <Select.Option key={m} value={m}>{m}</Select.Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="api_key"
            label="API Key"
            rules={editingModel ? [] : [{ required: true, message: '请输入 API Key' }]}
          >
            <Input.Password
              placeholder={editingModel ? '如不修改请留空' : '输入 API Key'}
              style={{ fontFamily: 'monospace' }}
            />
          </Form.Item>

          <Form.Item
            name="base_url"
            label="API Base URL"
          >
            <Input placeholder="API 接口地址" />
          </Form.Item>

          <Form.Item label="参数配置">
            <Row gutter={16}>
              <Col span={12}>
                <Form.Item
                  name="temperature"
                  label="Temperature"
                  initialValue={0.3}
                >
                  <InputNumber min={0} max={2} step={0.1} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item
                  name="max_tokens"
                  label="Max Tokens"
                  initialValue={4096}
                >
                  <InputNumber min={1} max={128000} step={1024} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
            </Row>
          </Form.Item>
        </Form>
      </Modal>

      {/* 提供商说明 */}
      <Card title="支持的提供商" style={{ marginTop: 16 }} size="small">
        <Row gutter={[16, 16]}>
          {providers.map((p) => (
            <Col span={8} key={p.provider}>
              <Card size="small" hoverable>
                <Space direction="vertical">
                  <strong>{p.name}</strong>
                  <Tag color="blue">{p.default_base_url}</Tag>
                  <div style={{ fontSize: 12, color: '#666' }}>
                    支持：{p.supported_models.join(', ')}
                  </div>
                </Space>
              </Card>
            </Col>
          ))}
        </Row>
      </Card>
    </div>
  );
};

export default ModelCenterPage;
