import React, { useState, useCallback } from 'react';
import {
  Card,
  Upload,
  Button,
  Table,
  Tag,
  Space,
  Steps,
  message,
  Row,
  Col,
  Select,
  Progress,
  Alert,
  Empty,
  List,
  Modal,
  Statistic,
  Descriptions,
  Result,
  Spin,
} from 'antd';
import {
  InboxOutlined,
  FileExcelOutlined,
  CheckCircleOutlined,
  ImportOutlined,
  ThunderboltOutlined,
  CloudUploadOutlined,
  DatabaseOutlined,
  ReloadOutlined,
  HistoryOutlined,
  BulbOutlined,
  LoadingOutlined,
} from '@ant-design/icons';
import type { UploadProps } from 'antd';
import {
  uploadExcel,
  mapFields,
  importData,
  listImports,
  analyzeImport,
  getAnalyzeResult,
  UploadResult,
} from '../api/copilotApi';

const { Dragger } = Upload;

const DataCenterPage: React.FC = () => {
  const [step, setStep] = useState(0);
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null);
  const [selectedType, setSelectedType] = useState<string>('sales');
  const [mappingResult, setMappingResult] = useState<any>(null);
  const [importResult, setImportResult] = useState<any>(null);
  const [imports, setImports] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  // 分析相关状态
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<any>(null);
  const [analysisModalVisible, setAnalysisModalVisible] = useState(false);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [pollingTimer, setPollingTimer] = useState<ReturnType<typeof setTimeout> | null>(null);

  const dataTypeOptions = [
    { value: 'sales', label: '销售数据' },
    { value: 'advertising', label: '广告数据' },
    { value: 'user', label: '用户数据' },
    { value: 'product', label: '商品数据' },
  ];

  const loadImports = useCallback(async () => {
    try {
      const data = await listImports();
      setImports(data);
    } catch {
      // 静默处理
    }
  }, []);

  React.useEffect(() => {
    loadImports();
  }, [loadImports]);

  // 清理定时器
  React.useEffect(() => {
    return () => {
      if (pollingTimer) {
        clearTimeout(pollingTimer);
      }
    };
  }, [pollingTimer]);

  const handleAnalyze = async (importId: string) => {
    try {
      setAnalyzingId(importId);
      setAnalysisModalVisible(true);
      setAnalysisLoading(true);
      setAnalysisResult({ analysis_status: 'in_progress', insights: [], summary: '' });

      await analyzeImport(importId);

      // 开始轮询分析结果
      pollAnalysisResult(importId);
    } catch (err: any) {
      message.error(err.message || '分析启动失败');
      setAnalyzingId(null);
      setAnalysisLoading(false);
    }
  };

  const pollAnalysisResult = (importId: string) => {
    let attempts = 0;
    const maxAttempts = 30; // 最多等待60秒

    const poll = async () => {
      try {
        attempts++;
        const result = await getAnalyzeResult(importId);

        setAnalysisResult(result);

        if (result.analysis_status === 'completed' || result.analysis_status === 'failed') {
          setAnalyzingId(null);
          setAnalysisLoading(false);
          // 刷新导入列表
          loadImports();
          return;
        }

        if (attempts >= maxAttempts) {
          setAnalyzingId(null);
          setAnalysisLoading(false);
          message.warning('分析超时，请稍后刷新查看结果');
          return;
        }

        // 继续轮询
        const timer = setTimeout(poll, 2000);
        setPollingTimer(timer);
      } catch {
        if (attempts < maxAttempts) {
          const timer = setTimeout(poll, 3000);
          setPollingTimer(timer);
        }
      }
    };

    poll();
  };

  const closeAnalysisModal = () => {
    if (pollingTimer) {
      clearTimeout(pollingTimer);
      setPollingTimer(null);
    }
    setAnalysisModalVisible(false);
    setAnalysisResult(null);
    setAnalyzingId(null);
    setAnalysisLoading(false);
  };

  const handleUpload: UploadProps['beforeUpload'] = async (file) => {
    const isExcel = file.name.match(/\.(xlsx|xls|csv)$/i);
    if (!isExcel) {
      message.error('只支持 Excel/CSV 文件');
      return Upload.LIST_IGNORE;
    }

    const isLt20M = file.size / 1024 / 1024 < 20;
    if (!isLt20M) {
      message.error('文件大小不能超过 20MB');
      return Upload.LIST_IGNORE;
    }

    setLoading(true);
    try {
      const result = await uploadExcel(file);
      setUploadResult(result);
      if (result.detected_types && result.detected_types.length > 0) {
        setSelectedType(result.detected_types[0].data_type);
      }
      setStep(1);
      message.success('文件解析成功');
    } catch (err: any) {
      message.error('上传失败: ' + (err.message || '未知错误'));
    } finally {
      setLoading(false);
    }
    return false; // 阻止默认上传
  };

  const handleAutoMapping = async () => {
    if (!uploadResult) return;
    setLoading(true);
    try {
      const autoMapping = uploadResult.auto_mapping;
      await mapFields(uploadResult.import_id, selectedType, autoMapping.mappings);
      setMappingResult({ ...autoMapping, dataType: selectedType });
      setStep(2);
      message.success('字段映射完成');
    } catch (err: any) {
      message.error('映射失败: ' + (err.message || '未知错误'));
    } finally {
      setLoading(false);
    }
  };

  const handleImport = async () => {
    if (!uploadResult) return;
    setLoading(true);
    try {
      const result = await importData(uploadResult.import_id, selectedType, true);
      setImportResult(result);
      setStep(3);
      message.success('数据入库成功');
      loadImports();
    } catch (err: any) {
      message.error('入库失败: ' + (err.message || '未知错误'));
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setStep(0);
    setUploadResult(null);
    setMappingResult(null);
    setImportResult(null);
  };

  // 步骤条
  const steps = [
    { title: '上传文件', icon: <CloudUploadOutlined /> },
    { title: '字段映射', icon: <DatabaseOutlined /> },
    { title: '数据入库', icon: <ImportOutlined /> },
    { title: '触发分析', icon: <ThunderboltOutlined /> },
  ];

  // 预览表格列
  const previewColumns = uploadResult?.preview?.map((p) => ({
    title: p.column,
    dataIndex: p.column,
    key: p.column,
    width: 150,
    render: (text: string, record: any, index: number) => {
      if (index === 0) {
        const colInfo = uploadResult.preview.find((x) => x.column === p.column);
        return (
          <div>
            <div style={{ fontWeight: 500 }}>{text}</div>
            <div style={{ fontSize: 11, color: '#999' }}>
              空值: {colInfo?.null_pct ?? 0}%
            </div>
          </div>
        );
      }
      return text;
    },
  })) || [];

  const getStatusColor = (status: string) => {
    const map: Record<string, string> = {
      pending: 'default',
      mapped: 'blue',
      completed: 'green',
      failed: 'red',
    };
    return map[status] || 'default';
  };

  const getStatusText = (status: string) => {
    const map: Record<string, string> = {
      pending: '待处理',
      mapped: '已映射',
      completed: '已完成',
      failed: '失败',
    };
    return map[status] || status;
  };

  return (
    <div>
      {/* 步骤条 */}
      <Card style={{ marginBottom: 16 }}>
        <Steps
          current={step}
          items={steps}
          size="small"
          status={loading ? 'process' : undefined}
        />
      </Card>

      {step === 0 && (
        <Card>
          <Row gutter={24}>
            <Col span={16}>
              <Dragger
                beforeUpload={handleUpload}
                showUploadList={false}
                accept=".xlsx,.xls,.csv"
                disabled={loading}
              >
                <p className="ant-upload-drag-icon">
                  <InboxOutlined style={{ fontSize: 48, color: '#1677ff' }} />
                </p>
                <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
                <p className="ant-upload-hint">
                  支持 Excel (.xlsx, .xls) 和 CSV 格式，最大 20MB
                </p>
              </Dragger>
            </Col>
            <Col span={8}>
              <Card title="支持的数据类型" size="small">
                <List
                  dataSource={dataTypeOptions}
                  renderItem={(item) => (
                    <List.Item>
                      <Space>
                        <FileExcelOutlined style={{ color: '#52c41a' }} />
                        {item.label}
                      </Space>
                    </List.Item>
                  )}
                />
              </Card>
            </Col>
          </Row>
        </Card>
      )}

      {step >= 1 && uploadResult && (
        <>
          {/* 文件信息 */}
          <Card title="文件信息" style={{ marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={4}>
                <Statistic title="文件名" value={uploadResult.file_name} valueStyle={{ fontSize: 14 }} />
              </Col>
              <Col span={4}>
                <Statistic
                  title="文件大小"
                  value={`${(uploadResult.file_size / 1024).toFixed(1)} KB`}
                />
              </Col>
              <Col span={4}>
                <Statistic title="Sheet 数量" value={uploadResult.sheets.length} />
              </Col>
              <Col span={4}>
                <Statistic
                  title="总行数"
                  value={uploadResult.sheets.reduce((sum, s) => sum + s.rows, 0)}
                />
              </Col>
              <Col span={8}>
                <div>
                  <div style={{ marginBottom: 8 }}>
                    <strong>AI 识别类型：</strong>
                    {uploadResult.detected_types?.map((t) => (
                      <Tag key={t.data_type} color="blue">
                        {t.name} ({t.score}分)
                      </Tag>
                    ))}
                  </div>
                  <Space>
                    <span>选择数据类型：</span>
                    <Select
                      value={selectedType}
                      onChange={setSelectedType}
                      style={{ width: 120 }}
                    >
                      {dataTypeOptions.map((opt) => (
                        <Select.Option key={opt.value} value={opt.value}>
                          {opt.label}
                        </Select.Option>
                      ))}
                    </Select>
                  </Space>
                </div>
              </Col>
            </Row>
          </Card>

          {/* 数据预览 */}
          <Card title="数据预览" style={{ marginBottom: 16 }}>
            {uploadResult.preview?.length > 0 ? (
              <Table
                dataSource={[1, 2, 3, 4, 5]}
                columns={uploadResult.preview.map((p) => ({
                  title: (
                    <div>
                      <div>{p.column}</div>
                      <Tag color="blue" style={{ fontSize: 10 }}>{p.dtype}</Tag>
                    </div>
                  ),
                  dataIndex: 'key',
                  key: p.column,
                  width: 150,
                  render: (_: any, __: any, index: number) => {
                    const sample = p.samples[index];
                    return sample || '-';
                  },
                }))}
                pagination={false}
                size="small"
                bordered
              />
            ) : (
              <Empty description="无数据预览" />
            )}
          </Card>

          {/* 字段映射 */}
          {step === 1 && (
            <Card
              title="步骤 2: 字段映射"
              style={{ marginBottom: 16 }}
              extra={
                <Space>
                  <Button onClick={handleReset}>重新上传</Button>
                  <Button type="primary" onClick={handleAutoMapping} loading={loading}>
                    自动映射字段
                  </Button>
                </Space>
              }
            >
              <Alert
                message="AI 将自动识别字段并映射到标准字段"
                description="你可以在映射完成后调整字段对应关系"
                type="info"
                showIcon
              />
            </Card>
          )}

          {step === 2 && mappingResult && (
            <>
              <Card title="映射结果" style={{ marginBottom: 16 }}>
                <Row gutter={16}>
                  <Col span={6}>
                    <Statistic title="总列数" value={mappingResult.total_columns} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="已映射" value={mappingResult.mapped_count} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="覆盖率" value={`${mappingResult.coverage}%`} />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="缺失必填字段"
                      value={mappingResult.missing_required?.length || 0}
                      valueStyle={{
                        color: (mappingResult.missing_required?.length || 0) > 0 ? '#cf1322' : '#3f8600',
                      }}
                    />
                  </Col>
                </Row>
                {mappingResult.mappings.length > 0 && (
                  <Table
                    dataSource={mappingResult.mappings.map((m: any, i: number) => ({ ...m, key: i }))}
                    columns={[
                      { title: 'Excel 列名', dataIndex: 'excel_column', key: 'excel_column' },
                      {
                        title: '映射字段',
                        dataIndex: 'standard_field',
                        key: 'standard_field',
                        render: (text: string) => <Tag color="green">{text}</Tag>,
                      },
                      {
                        title: '置信度',
                        dataIndex: 'confidence',
                        key: 'confidence',
                        render: (val: number) => (
                          <Progress percent={Math.round(val * 100)} size="small" />
                        ),
                      },
                    ]}
                    pagination={false}
                    size="small"
                    style={{ marginTop: 16 }}
                  />
                )}
                {mappingResult.unmapped?.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <span style={{ color: '#faad14' }}>未映射列：</span>
                    {mappingResult.unmapped.map((col: string) => (
                      <Tag key={col} color="orange">{col}</Tag>
                    ))}
                  </div>
                )}
              </Card>

              <Card
                extra={
                  <Space>
                    <Button onClick={() => setStep(1)}>返回</Button>
                    <Button type="primary" onClick={handleImport} loading={loading}>
                      确认入库并触发分析
                    </Button>
                  </Space>
                }
              >
                <Alert
                  message="点击确认后，数据将写入数据库并自动触发 Agent 分析"
                  type="warning"
                  showIcon
                />
              </Card>
            </>
          )}

          {step === 3 && importResult && (
            <Card title="导入完成">
              <Result
                status="success"
                title="数据入库成功"
                subTitle={`共导入 ${importResult.imported_rows} 条数据`}
                extra={[
                  <Button type="primary" key="continue" onClick={handleReset}>
                    继续上传
                  </Button>,
                ]}
              >
                <Descriptions column={2}>
                  <Descriptions.Item label="数据类型">
                    {dataTypeOptions.find((o) => o.value === importResult.data_type)?.label}
                  </Descriptions.Item>
                  <Descriptions.Item label="导入行数">
                    {importResult.imported_rows}
                  </Descriptions.Item>
                  {importResult.analysis && (
                    <>
                      <Descriptions.Item label="AI 洞察">
                        <Tag color="green">已生成 {importResult.analysis.rule_insights_count || 0} 条</Tag>
                      </Descriptions.Item>
                      <Descriptions.Item label="LLM 分析">
                        {importResult.analysis.llm_analysis?.triggered ? (
                          <Tag color="green">已完成</Tag>
                        ) : (
                          <Tag color="orange">规则降级</Tag>
                        )}
                      </Descriptions.Item>
                    </>
                  )}
                </Descriptions>

                {importResult.analysis?.rule_insights?.length > 0 && (
                  <Card size="small" title="AI 洞察" style={{ marginTop: 16 }}>
                    <List
                      size="small"
                      dataSource={importResult.analysis.rule_insights}
                      renderItem={(item: any) => (
                        <List.Item>
                          <Space>
                            <Tag color={item.level === 'critical' ? 'red' : item.level === 'warning' ? 'orange' : 'green'}>
                              {item.title}
                            </Tag>
                            <span style={{ color: '#666' }}>{item.reason}</span>
                          </Space>
                        </List.Item>
                      )}
                    />
                  </Card>
                )}

                {importResult.analysis?.message && (
                  <div style={{ marginTop: 12, color: '#666', fontSize: 13 }}>
                    {importResult.analysis.message}
                  </div>
                )}

                <div style={{ marginTop: 16 }}>
                  <Space>
                    <Button type="link" onClick={() => window.open('/insights', '_blank')}>
                      查看全部洞察 →
                    </Button>
                    <Button type="link" onClick={() => window.open('/overview', '_blank')}>
                      查看 AI 概览 →
                    </Button>
                  </Space>
                </div>
              </Result>
            </Card>
          )}
        </>
      )}

      {/* 导入历史 */}
      {imports.length > 0 && (
        <Card
          title={
            <Space>
              <HistoryOutlined />
              导入历史
            </Space>
          }
          style={{ marginTop: 16 }}
          extra={<Button icon={<ReloadOutlined />} onClick={loadImports}>刷新</Button>}
        >
          <Table
            dataSource={imports}
            columns={[
              { title: '文件名', dataIndex: 'file_name', key: 'file_name' },
              {
                title: '数据类型',
                dataIndex: 'data_type',
                key: 'data_type',
                render: (text: string) => (
                  <Tag color="blue">
                    {dataTypeOptions.find((o) => o.value === text)?.label || text}
                  </Tag>
                ),
              },
              { title: '状态', dataIndex: 'status', key: 'status', render: (text: string) => <Tag color={getStatusColor(text)}>{getStatusText(text)}</Tag> },
              { title: '总行数', dataIndex: 'total_rows', key: 'total_rows' },
              { title: '有效行数', dataIndex: 'valid_rows', key: 'valid_rows' },
              { title: '入库行数', dataIndex: 'imported_rows', key: 'imported_rows' },
              {
                title: '分析状态',
                key: 'analysis_status',
                render: (_: any, record: any) => {
                  const status = record.llm_analysis_status;
                  if (!status) return <Tag>未分析</Tag>;
                  if (status === 'completed') return <Tag color="success">已分析</Tag>;
                  if (status === 'in_progress') return <Tag color="processing"><LoadingOutlined /> 分析中</Tag>;
                  if (status === 'failed') return <Tag color="error">分析失败</Tag>;
                  return <Tag>{status}</Tag>;
                },
              },
              { title: '创建时间', dataIndex: 'created_at', key: 'created_at' },
              {
                title: '操作',
                key: 'action',
                fixed: 'right' as const,
                render: (_: any, record: any) => (
                  <Space>
                    <Button
                      type="link"
                      size="small"
                      icon={<BulbOutlined />}
                      disabled={record.status !== 'completed' || record.imported_rows === 0}
                      loading={analyzingId === record.id}
                      onClick={() => handleAnalyze(record.id)}
                    >
                      分析
                    </Button>
                  </Space>
                ),
              },
            ]}
            pagination={{ pageSize: 10 }}
            size="small"
            scroll={{ x: 1200 }}
          />
        </Card>
      )}

      {/* 分析结果弹窗 */}
      <Modal
        title={
          <Space>
            <BulbOutlined style={{ color: '#faad14' }} />
            AI 数据分析结果
          </Space>
        }
        open={analysisModalVisible}
        onCancel={closeAnalysisModal}
        footer={[
          <Button key="close" onClick={closeAnalysisModal}>
            关闭
          </Button>,
          analysisResult?.analysis_status === 'completed' && (
            <Button
              key="view-all"
              type="primary"
              onClick={() => {
                closeAnalysisModal();
                window.open('/insights', '_blank');
              }}
            >
              查看全部洞察
            </Button>
          ),
        ].filter(Boolean)}
        width={720}
      >
        {analysisLoading && analysisResult?.analysis_status === 'in_progress' && (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <Spin indicator={<LoadingOutlined style={{ fontSize: 24 }} spin />} />
            <p style={{ marginTop: 16, color: '#666' }}>AI 正在分析数据，请稍候...</p>
          </div>
        )}

        {!analysisLoading && analysisResult?.analysis_status === 'completed' && (
          <div>
            {analysisResult.summary && (
              <Alert
                message="分析摘要"
                description={analysisResult.summary}
                type="success"
                showIcon
                style={{ marginBottom: 16 }}
              />
            )}

            {analysisResult.insights && analysisResult.insights.length > 0 && (
              <>
                <div style={{ fontWeight: 600, marginBottom: 12 }}>
                  发现 {analysisResult.insights.length} 条洞察
                </div>
                <List
                  size="small"
                  dataSource={analysisResult.insights}
                  renderItem={(insight: any) => (
                    <List.Item>
                      <Card
                        size="small"
                        style={{ width: '100%' }}
                        bodyStyle={{ padding: 12 }}
                      >
                        <Space direction="vertical" style={{ width: '100%' }}>
                          <Space>
                            <Tag
                              color={
                                insight.level === 'critical' ? 'red' :
                                insight.level === 'high' ? 'orange' :
                                insight.level === 'warning' ? 'gold' :
                                insight.level === 'opportunity' ? 'green' : 'blue'
                              }
                            >
                              {insight.level === 'critical' ? '严重' :
                               insight.level === 'high' ? '高' :
                               insight.level === 'warning' ? '预警' :
                               insight.level === 'opportunity' ? '机会' : '信息'}
                            </Tag>
                            <span style={{ fontWeight: 600 }}>{insight.title}</span>
                          </Space>
                          <div style={{ color: '#666', fontSize: 13 }}>
                            {insight.reason}
                          </div>
                          {insight.suggestion && (
                            <div style={{ color: '#1890ff', fontSize: 13 }}>
                              💡 建议：{insight.suggestion}
                            </div>
                          )}
                        </Space>
                      </Card>
                    </List.Item>
                  )}
                />
              </>
            )}

            {(!analysisResult.insights || analysisResult.insights.length === 0) && analysisResult.summary && (
              <Empty description={analysisResult.summary} />
            )}
          </div>
        )}

        {analysisResult?.analysis_status === 'failed' && (
          <Result
            status="error"
            title="分析失败"
            subTitle="请稍后重试或联系管理员"
          />
        )}
      </Modal>
    </div>
  );
};

export default DataCenterPage;
