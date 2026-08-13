import React, { useState, useEffect } from 'react';
import {
  Card,
  List,
  Button,
  Input,
  Modal,
  Upload,
  Table,
  Tag,
  Space,
  Empty,
  message,
  Tree,
  Tooltip,
  Badge,
  Progress,
  Form,
  Input as AntInput,
} from 'antd';
import {
  PlusOutlined,
  DeleteOutlined,
  FolderOutlined,
  FileTextOutlined,
  CloudUploadOutlined,
  SearchOutlined,
  DatabaseOutlined,
  FileProtectOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import type { UploadProps } from 'antd';
import {
  listKnowledgeBases,
  createKnowledgeBase,
  deleteKnowledgeBase,
  uploadKnowledgeDoc,
  listKnowledgeDocs,
  searchKnowledge,
  KnowledgeBase,
  KnowledgeDocument,
} from '../api/copilotApi';

const KnowledgeCenterPage: React.FC = () => {
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[]>([]);
  const [currentKB, setCurrentKB] = useState<KnowledgeBase | null>(null);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [searchModalVisible, setSearchModalVisible] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any>(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [createForm] = Form.useForm();
  const [uploadFileList, setUploadFileList] = useState<any[]>([]);

  const loadKnowledgeBases = async () => {
    setLoading(true);
    try {
      const data = await listKnowledgeBases();
      setKnowledgeBases(data);
    } catch {
      message.error('加载失败');
    } finally {
      setLoading(false);
    }
  };

  const loadDocuments = async (kbId: string) => {
    try {
      const data = await listKnowledgeDocs(kbId);
      setDocuments(data);
    } catch {
      message.error('加载文档失败');
    }
  };

  useEffect(() => {
    loadKnowledgeBases();
  }, []);

  const handleCreate = async () => {
    try {
      const values = await createForm.validateFields();
      await createKnowledgeBase(values.name, values.description);
      message.success('创建成功');
      setCreateModalVisible(false);
      createForm.resetFields();
      loadKnowledgeBases();
    } catch {
      // 验证失败
    }
  };

  const handleDeleteKB = async (kb: KnowledgeBase) => {
    Modal.confirm({
      title: '确认删除',
      content: `删除知识库 "${kb.name}" 及其所有文档？`,
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await deleteKnowledgeBase(kb.id);
          if (currentKB?.id === kb.id) {
            setCurrentKB(null);
            setDocuments([]);
          }
          message.success('删除成功');
          loadKnowledgeBases();
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  const handleSelectKB = (kb: KnowledgeBase) => {
    setCurrentKB(kb);
    loadDocuments(kb.id);
  };

  const handleUpload: UploadProps['beforeUpload'] = async (file) => {
    if (!currentKB) {
      message.warning('请先选择一个知识库');
      return Upload.LIST_IGNORE;
    }

    const ext = file.name.toLowerCase().split('.').pop();
    const allowed = ['pdf', 'docx', 'xlsx', 'csv', 'txt', 'md'];
    if (!allowed.includes(ext || '')) {
      message.error('不支持的文件类型');
      return Upload.LIST_IGNORE;
    }

    setUploadLoading(true);
    try {
      const result = await uploadKnowledgeDoc(currentKB.id, file);
      message.success(`上传成功，已切分 ${result.chunk_count} 个片段`);
      loadDocuments(currentKB.id);
      loadKnowledgeBases();
    } catch (err: any) {
      message.error('上传失败: ' + (err.message || '未知错误'));
    } finally {
      setUploadLoading(false);
      setUploadFileList([]);
    }
    return false;
  };

  const handleSearch = async () => {
    if (!currentKB || !searchQuery.trim()) return;
    setSearchLoading(true);
    setSearchResults(null);
    try {
      const result = await searchKnowledge(currentKB.id, searchQuery.trim());
      setSearchResults(result);
    } catch {
      message.error('搜索失败');
    } finally {
      setSearchLoading(false);
    }
  };

  const formatDate = (dateStr: string) => {
    try {
      return new Date(dateStr).toLocaleString('zh-CN');
    } catch {
      return dateStr;
    }
  };

  return (
    <div style={{ display: 'flex', gap: 16, height: '100%', minHeight: 0 }}>
      {/* 左侧知识库列表 */}
      <Card
        title={
          <Space>
            <DatabaseOutlined />
            知识库列表
          </Space>
        }
        extra={
          <Button type="primary" size="small" icon={<PlusOutlined />} onClick={() => setCreateModalVisible(true)}>
            新建
          </Button>
        }
        style={{ width: 280, flexShrink: 0, height: '100%', overflow: 'hidden' }}
        bodyStyle={{ padding: 0, height: '100%', overflow: 'auto' }}
      >
        {knowledgeBases.length === 0 ? (
          <Empty description="暂无知识库" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        ) : (
          <List
            dataSource={knowledgeBases}
            renderItem={(kb) => {
              const isActive = currentKB?.id === kb.id;
              return (
                <List.Item
                  onClick={() => handleSelectKB(kb)}
                  style={{
                    cursor: 'pointer',
                    background: isActive ? '#e6f4ff' : 'transparent',
                    borderLeft: isActive ? '3px solid #1677ff' : '3px solid transparent',
                    padding: '12px 16px',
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
                    <FolderOutlined style={{ color: '#1677ff', fontSize: 20, marginRight: 12 }} />
                    <div style={{ flex: 1, overflow: 'hidden' }}>
                      <div style={{ fontWeight: 500 }}>{kb.name}</div>
                      <div style={{ fontSize: 12, color: '#999' }}>
                        <Badge count={kb.document_count} showZero style={{ backgroundColor: '#52c41a' }} />
                        <span style={{ marginLeft: 8 }}>{formatDate(kb.created_at)}</span>
                      </div>
                    </div>
                    <Button
                      type="text"
                      size="small"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={(e) => { e.stopPropagation(); handleDeleteKB(kb); }}
                    />
                  </div>
                </List.Item>
              );
            }}
          />
        )}
      </Card>

      {/* 右侧文档详情 */}
      <Card
        style={{ flex: 1, overflow: 'auto' }}
        bodyStyle={{ padding: 16 }}
      >
        {!currentKB ? (
          <Empty
            description={
              <div>
                <DatabaseOutlined style={{ fontSize: 48, color: '#1677ff', marginBottom: 16 }} />
                <div style={{ fontSize: 16, fontWeight: 500 }}>请选择或创建一个知识库</div>
                <div style={{ color: '#999', marginTop: 8 }}>
                  选择左侧知识库查看文档，或点击"新建"创建知识库
                </div>
              </div>
            }
          />
        ) : (
          <>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <div>
                <h3 style={{ margin: 0 }}>{currentKB.name}</h3>
                <div style={{ color: '#999', fontSize: 13 }}>
                  {currentKB.description || '暂无描述'}
                </div>
              </div>
              <Space>
                <Button onClick={() => setSearchModalVisible(true)} icon={<SearchOutlined />}>
                  搜索知识
                </Button>
                <Button
                  type="primary"
                  icon={<CloudUploadOutlined />}
                  onClick={() => setUploadModalVisible(true)}
                >
                  上传文档
                </Button>
              </Space>
            </div>

            {/* 文档列表 */}
            <Card title="文档列表" size="small">
              {documents.length === 0 ? (
                <Empty description="暂无文档，点击右上角上传" image={Empty.PRESENTED_IMAGE_SIMPLE} />
              ) : (
                <Table
                  dataSource={documents}
                  columns={[
                    {
                      title: '文档名',
                      dataIndex: 'file_name',
                      key: 'file_name',
                      render: (text: string) => (
                        <Space>
                          <FileTextOutlined style={{ color: '#1677ff' }} />
                          {text}
                        </Space>
                      ),
                    },
                    {
                      title: '类型',
                      dataIndex: 'file_type',
                      key: 'file_type',
                      render: (text: string) => <Tag>{text?.toUpperCase()}</Tag>,
                    },
                    {
                      title: '状态',
                      dataIndex: 'status',
                      key: 'status',
                      render: (text: string) => (
                        <Tag color={text === 'completed' ? 'green' : text === 'failed' ? 'red' : 'default'}>
                          {text === 'completed' ? '已处理' : text === 'failed' ? '失败' : '处理中'}
                        </Tag>
                      ),
                    },
                    {
                      title: '片段数',
                      dataIndex: 'chunk_count',
                      key: 'chunk_count',
                    },
                    {
                      title: '上传时间',
                      dataIndex: 'created_at',
                      key: 'created_at',
                      render: (text: string) => formatDate(text),
                    },
                  ]}
                  pagination={false}
                  size="small"
                />
              )}
            </Card>
          </>
        )}
      </Card>

      {/* 创建知识库 Modal */}
      <Modal
        title="创建知识库"
        open={createModalVisible}
        onCancel={() => setCreateModalVisible(false)}
        onOk={handleCreate}
        okText="创建"
      >
        <Form form={createForm} layout="vertical">
          <Form.Item name="name" label="知识库名称" rules={[{ required: true, message: '请输入名称' }]}>
            <Input placeholder="如：产品手册、FAQ、行业知识等" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea placeholder="知识库的简要描述" rows={3} />
          </Form.Item>
        </Form>
      </Modal>

      {/* 上传文档 Modal */}
      <Modal
        title={`上传文档到 "${currentKB?.name}"`}
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setUploadModalVisible(false)}>关闭</Button>,
        ]}
      >
        <Upload.Dragger
          beforeUpload={handleUpload}
          multiple
          showUploadList={true}
          fileList={uploadFileList}
          onChange={({ fileList }) => setUploadFileList(fileList.slice(-3))}
          accept=".pdf,.docx,.xlsx,.csv,.txt,.md"
          disabled={uploadLoading}
        >
          <p className="ant-upload-drag-icon">
            <CloudUploadOutlined style={{ fontSize: 48, color: '#1677ff' }} />
          </p>
          <p className="ant-upload-text">点击或拖拽文件到此区域</p>
          <p className="ant-upload-hint">
            支持 PDF、Word、Excel、TXT、Markdown 等格式
          </p>
        </Upload.Dragger>
        {uploadLoading && <Progress percent={50} status="active" style={{ marginTop: 16 }} />}
      </Modal>

      {/* 搜索 Modal */}
      <Modal
        title="知识搜索"
        open={searchModalVisible}
        onCancel={() => { setSearchModalVisible(false); setSearchResults(null); }}
        footer={[
          <Button key="close" onClick={() => { setSearchModalVisible(false); setSearchResults(null); }}>关闭</Button>,
        ]}
        width={700}
      >
        <Space style={{ width: '100%', marginBottom: 16 }}>
          <AntInput
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="输入问题，如：如何处理客户投诉"
            onPressEnter={handleSearch}
            prefix={<SearchOutlined />}
          />
          <Button type="primary" onClick={handleSearch} loading={searchLoading}>搜索</Button>
        </Space>

        {searchResults && (
          <div>
            <div style={{ marginBottom: 12, color: '#666' }}>
              共 {searchResults.total_chunks} 个片段，匹配 {searchResults.matched} 个
            </div>
            {searchResults.results?.length > 0 ? (
              <List
                dataSource={searchResults.results}
                renderItem={(item: any) => (
                  <List.Item>
                    <Card size="small" style={{ width: '100%' }}>
                      <Space direction="vertical" style={{ width: '100%' }}>
                        <Space>
                          <Tag color="blue">{item.doc_name}</Tag>
                          <Tag color="green">相关度: {item.relevance_score}</Tag>
                        </Space>
                        <div style={{ color: '#333', maxHeight: 100, overflow: 'auto' }}>
                          {item.text}
                        </div>
                      </Space>
                    </Card>
                  </List.Item>
                )}
              />
            ) : (
              <Empty description="未找到相关内容" />
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default KnowledgeCenterPage;
