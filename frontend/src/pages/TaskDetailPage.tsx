import { useState, useEffect, useMemo, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card,
  Tag,
  Button,
  Space,
  Tooltip,
  message,
  Spin,
  Typography,
  Row,
  Col,
  Statistic,
  Select,
  Popconfirm,
  Badge,
  Progress,
  Collapse,
  Empty,
  Divider,
  Modal,
  Input,
} from 'antd';
import {
  ArrowLeftOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  ExclamationCircleOutlined,
  InfoCircleOutlined,
  CheckOutlined,
  StopOutlined,
  WarningOutlined,
  SafetyCertificateOutlined,
  AimOutlined,
  EditOutlined,
  DownloadOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import dayjs from 'dayjs';

import { taskApi, createSSEConnection } from '../services/api';
import type { TaskDetail, ProofreadIssue, IssueCategory, IssueSeverity, IssueAction } from '../types';

const { Title, Text } = Typography;

const severityConfig: Record<IssueSeverity, { color: string; bgColor: string; icon: React.ReactNode; label: string }> = {
  error: { color: '#ff4d4f', bgColor: '#fff1f0', icon: <CloseCircleOutlined />, label: '错误' },
  warning: { color: '#faad14', bgColor: '#fffbe6', icon: <ExclamationCircleOutlined />, label: '警告' },
  info: { color: '#1890ff', bgColor: '#e6f7ff', icon: <InfoCircleOutlined />, label: '信息' },
  suggestion: { color: '#52c41a', bgColor: '#f6ffed', icon: <CheckCircleOutlined />, label: '建议' },
};

const categoryLabels: Record<IssueCategory, string> = {
  typo: '字词纠错',
  grammar: '语法检查',
  word_order: '语序调整',
  punctuation: '标点规范',
  sensitive_word: '敏感词',
  knowledge: '知识错误',
  collocation: '固定搭配',
  political: '政治差错',
  ideology: '意识形态',
};

const actionConfig: Record<IssueAction, { color: string; label: string }> = {
  pending: { color: 'default', label: '待处理' },
  accepted: { color: 'success', label: '已采纳' },
  ignored: { color: 'warning', label: '已忽略' },
  false_positive: { color: 'purple', label: '误报' },
  edited: { color: 'processing', label: '已编辑' },
};

export default function TaskDetailPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState<string | undefined>();
  const [highlightedIssueId, setHighlightedIssueId] = useState<string | null>(null);
  const documentRef = useRef<HTMLDivElement>(null);
  const issueRefs = useRef<Map<string, HTMLSpanElement>>(new Map());
  const [editModalVisible, setEditModalVisible] = useState(false);
  const [editingIssue, setEditingIssue] = useState<ProofreadIssue | null>(null);
  const [editText, setEditText] = useState('');
  const [exporting, setExporting] = useState(false);

  const fetchTask = async () => {
    if (!taskId) return;
    setLoading(true);
    try {
      const data = await taskApi.get(taskId);
      setTask(data);
    } catch {
      message.error('加载任务详情失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTask();
  }, [taskId]);

  useEffect(() => {
    if (!task || !taskId || task.status !== 'processing') return;

    const sse = createSSEConnection(
      taskId,
      (data) => {
        if (data.type === 'completed' || data.progress >= 100) {
          fetchTask();
        }
      },
      () => {
        setTimeout(fetchTask, 3000);
      },
    );

    return () => sse.close();
  }, [task?.status]);

  const handleAction = async (issueId: string, action: IssueAction) => {
    if (!taskId || !task) return;
    try {
      const updatedIssue = await taskApi.updateIssueAction(taskId, issueId, action);
      setTask((prev) =>
        prev
          ? {
              ...prev,
              issues: prev.issues.map((issue) =>
                issue.id === issueId ? { ...issue, action: updatedIssue.action } : issue,
              ),
            }
          : null,
      );
      message.success('操作成功');
    } catch {
      message.error('操作失败');
    }
  };

  const handleConfirm = async () => {
    if (!taskId) return;
    try {
      await taskApi.confirm(taskId);
      message.success('任务已确认');
      fetchTask();
    } catch {
      message.error('确认失败');
    }
  };

  const handleEdit = (issue: ProofreadIssue) => {
    setEditingIssue(issue);
    setEditText(issue.edited_text || issue.suggested_text || issue.original_text);
    setEditModalVisible(true);
  };

  const handleEditSave = async () => {
    if (!taskId || !editingIssue || !task) return;
    try {
      const updatedIssue = await taskApi.editIssue(taskId, editingIssue.id, editText);
      setTask((prev) =>
        prev
          ? {
              ...prev,
              issues: prev.issues.map((issue) =>
                issue.id === editingIssue.id
                  ? { ...issue, action: updatedIssue.action, edited_text: updatedIssue.edited_text }
                  : issue,
              ),
            }
          : null,
      );
      message.success('编辑成功');
      setEditModalVisible(false);
      setEditingIssue(null);
    } catch {
      message.error('编辑失败');
    }
  };

  const handleExport = async () => {
    if (!taskId) return;
    setExporting(true);
    try {
      const blob = await taskApi.exportDocument(taskId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `校对文档_${taskId}.docx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      message.success('导出成功');
    } catch (error: unknown) {
      let errorMsg = '导出失败';
      if (error instanceof Error && 'response' in error) {
        const axiosError = error as { response?: { data?: Blob } };
        if (axiosError.response?.data instanceof Blob) {
          try {
            const text = await axiosError.response.data.text();
            const json = JSON.parse(text);
            errorMsg = json.detail || errorMsg;
          } catch {
            // ignore parse error
          }
        }
      }
      message.error(errorMsg);
    } finally {
      setExporting(false);
    }
  };

  const handleDelete = async () => {
    if (!taskId) return;
    try {
      await taskApi.delete(taskId);
      message.success('删除成功');
      navigate('/tasks');
    } catch {
      message.error('删除失败');
    }
  };

  const filteredIssues = useMemo(() => {
    if (!task) return [];
    return task.issues.filter((issue) => {
      if (categoryFilter && issue.category !== categoryFilter) return false;
      return true;
    });
  }, [task, categoryFilter]);

  const issuesByCategory = useMemo(() => {
    const grouped: Record<string, ProofreadIssue[]> = {};
    filteredIssues.forEach((issue) => {
      if (!grouped[issue.category]) {
        grouped[issue.category] = [];
      }
      grouped[issue.category].push(issue);
    });
    return grouped;
  }, [filteredIssues]);

  const scrollToIssue = useCallback((issueId: string) => {
    setHighlightedIssueId(issueId);
    const element = issueRefs.current.get(issueId);
    if (element && documentRef.current) {
      element.scrollIntoView({ behavior: 'smooth', block: 'center' });
      setTimeout(() => setHighlightedIssueId(null), 2000);
    }
  }, []);

  const getDisplayText = useCallback((issue: ProofreadIssue): string => {
    switch (issue.action) {
      case 'accepted':
        return issue.suggested_text || issue.original_text;
      case 'edited':
        return issue.edited_text || issue.original_text;
      default:
        return issue.original_text;
    }
  }, []);

  interface PositionMapping {
    previewStart: number;
    previewEnd: number;
    originalStart: number;
    originalEnd: number;
    issueId: string;
  }

  const buildPreviewContent = useCallback((
    originalContent: string,
    issues: ProofreadIssue[]
  ): { previewContent: string; mappings: PositionMapping[] } => {
    const sortedIssues = issues
      .filter((i) => i.position_start !== null && i.position_end !== null)
      .sort((a, b) => a.position_start! - b.position_start!);

    const mappings: PositionMapping[] = [];
    let previewContent = '';
    let previewPos = 0;
    let lastOriginalEnd = 0;

    for (const issue of sortedIssues) {
      const origStart = issue.position_start!;
      const origEnd = issue.position_end!;

      if (origStart > lastOriginalEnd) {
        const normalText = originalContent.slice(lastOriginalEnd, origStart);
        previewContent += normalText;
        previewPos += normalText.length;
      }

      const displayText = getDisplayText(issue);

      mappings.push({
        previewStart: previewPos,
        previewEnd: previewPos + displayText.length,
        originalStart: origStart,
        originalEnd: origEnd,
        issueId: issue.id,
      });

      previewContent += displayText;
      previewPos += displayText.length;
      lastOriginalEnd = origEnd;
    }

    if (lastOriginalEnd < originalContent.length) {
      previewContent += originalContent.slice(lastOriginalEnd);
    }

    return { previewContent, mappings };
  }, [getDisplayText]);

  const { previewContent, mappings } = useMemo(() => {
    if (!task?.document_content) return { previewContent: '', mappings: [] };
    return buildPreviewContent(task.document_content, filteredIssues);
  }, [task?.document_content, filteredIssues, buildPreviewContent]);

  const renderDocumentContent = useMemo(() => {
    if (!previewContent || mappings.length === 0) {
      if (!task?.document_content) return null;
      return <Text style={{ whiteSpace: 'pre-wrap' }}>{task.document_content}</Text>;
    }

    const elements: React.ReactNode[] = [];
    let lastIndex = 0;

    for (const mapping of mappings) {
      if (mapping.previewStart > lastIndex) {
        elements.push(
          <span key={`text-${mapping.previewStart}`}>
            {previewContent.slice(lastIndex, mapping.previewStart)}
          </span>
        );
      }

      const issue = filteredIssues.find((i) => i.id === mapping.issueId);
      if (issue) {
        const config = severityConfig[issue.severity];
        const isHighlighted = highlightedIssueId === issue.id;

        const tooltipContent = (
          <div>
            <div><strong>{categoryLabels[issue.category]}</strong></div>
            <div>{issue.description}</div>
            {issue.action === 'accepted' && issue.suggested_text && (
              <div>已采纳：{issue.suggested_text}</div>
            )}
            {issue.action === 'edited' && issue.edited_text && (
              <div>已修改为：{issue.edited_text}</div>
            )}
            {issue.action === 'pending' && issue.suggested_text && (
              <div>建议：{issue.suggested_text}</div>
            )}
          </div>
        );

        elements.push(
          <Tooltip key={mapping.issueId} title={tooltipContent}>
            <span
              ref={(el) => {
                if (el) issueRefs.current.set(issue.id, el);
              }}
              style={{
                backgroundColor: isHighlighted ? '#ffe58f' : config.bgColor,
                color: config.color,
                borderBottom: `2px solid ${config.color}`,
                cursor: 'pointer',
                transition: 'background-color 0.3s',
              }}
            >
              {previewContent.slice(mapping.previewStart, mapping.previewEnd)}
            </span>
          </Tooltip>
        );
      }

      lastIndex = mapping.previewEnd;
    }

    if (lastIndex < previewContent.length) {
      elements.push(<span key="text-end">{previewContent.slice(lastIndex)}</span>);
    }

    return <Text style={{ whiteSpace: 'pre-wrap' }}>{elements}</Text>;
  }, [previewContent, mappings, filteredIssues, highlightedIssueId, task?.document_content]);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 100 }}>
        <Spin size="large" tip="加载中..." />
      </div>
    );
  }

  if (!task) {
    return <div>任务不存在</div>;
  }

  return (
    <div style={{ height: 'calc(100vh - 64px)', display: 'flex', flexDirection: 'column' }}>
      <Space style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/tasks')}>
          返回列表
        </Button>
        {task.status === 'completed' && (
          <Popconfirm title="确认所有校对结果？" onConfirm={handleConfirm}>
            <Button type="primary" icon={<SafetyCertificateOutlined />}>
              确认结果
            </Button>
          </Popconfirm>
        )}
        {task.status === 'confirmed' && (
          <Button
            type="primary"
            icon={<DownloadOutlined />}
            onClick={handleExport}
            loading={exporting}
          >
            导出文档
          </Button>
        )}
        <Popconfirm
          title="确定删除该任务？"
          description="删除后将无法恢复"
          onConfirm={handleDelete}
          okText="确定"
          cancelText="取消"
        >
          <Button danger icon={<DeleteOutlined />}>
            删除任务
          </Button>
        </Popconfirm>
      </Space>

      <Card style={{ marginBottom: 16 }} size="small">
        <Row gutter={24}>
          <Col span={4}>
            <Statistic title="总问题数" value={task.total_issues} />
          </Col>
          <Col span={4}>
            <Statistic
              title="错误"
              value={task.error_count}
              valueStyle={{ color: '#ff4d4f' }}
              prefix={<CloseCircleOutlined />}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="警告"
              value={task.warning_count}
              valueStyle={{ color: '#faad14' }}
              prefix={<ExclamationCircleOutlined />}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="进度"
              value={Math.round(task.progress)}
              suffix="%"
            />
          </Col>
          <Col span={4}>
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <Text type="secondary" style={{ fontSize: 12, marginBottom: 4 }}>状态</Text>
              <Tag color={task.status === 'completed' ? 'success' : task.status === 'failed' ? 'error' : 'processing'}>
                {task.status}
              </Tag>
            </div>
          </Col>
          <Col span={4}>
            <Text type="secondary">{dayjs(task.created_at).format('YYYY-MM-DD HH:mm')}</Text>
          </Col>
        </Row>
        {task.status === 'processing' && (
          <Progress percent={Math.round(task.progress)} status="active" style={{ marginTop: 16 }} />
        )}
      </Card>

      <div style={{ flex: 1, display: 'flex', gap: 16, overflow: 'hidden' }}>
        <Card
          title="文档内容"
          style={{ flex: '1 1 60%', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}
          bodyStyle={{ flex: 1, overflow: 'auto', padding: 16 }}
        >
          <div ref={documentRef}>{renderDocumentContent}</div>
        </Card>

        <Card
          title={
            <Space>
              <span>错误列表</span>
              <Badge count={filteredIssues.length} style={{ backgroundColor: '#1890ff' }} />
            </Space>
          }
          extra={
            <Select
              placeholder="按分类筛选"
              allowClear
              style={{ width: 140 }}
              value={categoryFilter}
              onChange={setCategoryFilter}
              options={Object.entries(categoryLabels).map(([k, v]) => ({ value: k, label: v }))}
            />
          }
          style={{ flex: '1 1 40%', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}
          bodyStyle={{ flex: 1, overflow: 'auto', padding: '8px 16px' }}
        >
          {filteredIssues.length === 0 ? (
            <Empty description="暂无问题" style={{ marginTop: 60 }} />
          ) : (
            <Collapse
              accordion={false}
              defaultActiveKey={Object.keys(issuesByCategory)}
              style={{ border: 'none', background: 'transparent' }}
            >
              {Object.entries(issuesByCategory).map(([category, issues]) => (
                <Collapse.Panel
                  key={category}
                  header={
                    <Space>
                      <Tag>{categoryLabels[category as IssueCategory] || category}</Tag>
                      <Badge count={issues.length} style={{ backgroundColor: '#999' }} />
                    </Space>
                  }
                  style={{ marginBottom: 8 }}
                >
                  {issues.map((issue) => (
                    <Card
                      key={issue.id}
                      size="small"
                      style={{
                        marginBottom: 8,
                        borderLeft: `3px solid ${severityConfig[issue.severity].color}`,
                        cursor: 'pointer',
                      }}
                      onClick={() => {
                        if (issue.position_start !== null) {
                          scrollToIssue(issue.id);
                        }
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                        <div style={{ flex: 1, marginRight: 8 }}>
                          <Space size={4}>
                            <Tag color={severityConfig[issue.severity].color} style={{ margin: 0 }}>
                              {severityConfig[issue.severity].label}
                            </Tag>
                            <Tag color={actionConfig[issue.action].color}>
                              {actionConfig[issue.action].label}
                            </Tag>
                            {issue.position_start !== null && (
                              <Tooltip title="点击定位">
                                <AimOutlined style={{ color: '#1890ff' }} />
                              </Tooltip>
                            )}
                          </Space>
                          <div style={{ marginTop: 4 }}>
                            <Text type="danger" strong>
                              {issue.original_text.length > 20 ? issue.original_text.slice(0, 20) + '...' : issue.original_text}
                            </Text>
                            {issue.suggested_text && (
                              <>
                                <Text> → </Text>
                                <Text type="success" strong>
                                  {issue.suggested_text.length > 20 ? issue.suggested_text.slice(0, 20) + '...' : issue.suggested_text}
                                </Text>
                              </>
                            )}
                          </div>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            {issue.description}
                          </Text>
                        </div>
                        <Space size={0}>
                          <Tooltip title="采纳">
                            <Button
                              type="text"
                              size="small"
                              icon={<CheckOutlined />}
                              onClick={(e) => {
                                e.stopPropagation();
                                handleAction(issue.id, 'accepted');
                              }}
                              disabled={issue.action === 'accepted'}
                              style={{ color: issue.action === 'accepted' ? '#52c41a' : undefined }}
                            />
                          </Tooltip>
                          <Tooltip title="忽略">
                            <Button
                              type="text"
                              size="small"
                              icon={<StopOutlined />}
                              onClick={(e) => {
                                e.stopPropagation();
                                handleAction(issue.id, 'ignored');
                              }}
                              disabled={issue.action === 'ignored'}
                            />
                          </Tooltip>
                          <Tooltip title="误报">
                            <Button
                              type="text"
                              size="small"
                              icon={<WarningOutlined />}
                              onClick={(e) => {
                                e.stopPropagation();
                                handleAction(issue.id, 'false_positive');
                              }}
                              disabled={issue.action === 'false_positive'}
                            />
                          </Tooltip>
                          <Tooltip title="编辑">
                            <Button
                              type="text"
                              size="small"
                              icon={<EditOutlined />}
                              onClick={(e) => {
                                e.stopPropagation();
                                handleEdit(issue);
                              }}
                              style={{ color: issue.action === 'edited' ? '#1890ff' : undefined }}
                            />
                          </Tooltip>
                        </Space>
                      </div>
                    </Card>
                  ))}
                </Collapse.Panel>
              ))}
            </Collapse>
          )}
        </Card>
      </div>

      <Modal
        title="编辑修改内容"
        open={editModalVisible}
        onOk={handleEditSave}
        onCancel={() => {
          setEditModalVisible(false);
          setEditingIssue(null);
        }}
        okText="保存"
        cancelText="取消"
      >
        {editingIssue && (
          <div>
            <div style={{ marginBottom: 16 }}>
              <Text type="secondary">原文：</Text>
              <Text strong>{editingIssue.original_text}</Text>
            </div>
            {editingIssue.suggested_text && (
              <div style={{ marginBottom: 16 }}>
                <Text type="secondary">建议：</Text>
                <Text type="success" strong>{editingIssue.suggested_text}</Text>
              </div>
            )}
            <div>
              <Text type="secondary">修改为：</Text>
              <Input.TextArea
                value={editText}
                onChange={(e) => setEditText(e.target.value)}
                rows={3}
                placeholder="请输入修改后的文本"
              />
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
