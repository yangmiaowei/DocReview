import { useState, useEffect, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card,
  Descriptions,
  Tag,
  Button,
  Space,
  Table,
  Tooltip,
  message,
  Spin,
  Typography,
  Row,
  Col,
  Statistic,
  Select,
  Modal,
  Input,
  Popconfirm,
  Badge,
  Progress,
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
} from '@ant-design/icons';
import dayjs from 'dayjs';

import { taskApi, createSSEConnection } from '../services/api';
import type { TaskDetail, ProofreadIssue, IssueCategory, IssueSeverity, IssueAction } from '../types';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

const severityConfig: Record<IssueSeverity, { color: string; icon: React.ReactNode; label: string }> = {
  error: { color: 'red', icon: <CloseCircleOutlined />, label: '错误' },
  warning: { color: 'orange', icon: <ExclamationCircleOutlined />, label: '警告' },
  info: { color: 'blue', icon: <InfoCircleOutlined />, label: '信息' },
  suggestion: { color: 'green', icon: <CheckCircleOutlined />, label: '建议' },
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
};

export default function TaskDetailPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState<string | undefined>();
  const [severityFilter, setSeverityFilter] = useState<string | undefined>();
  const [selectedRowKeys, setSelectedRowKeys] = useState<string[]>([]);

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

  // SSE 进度监听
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
    if (!taskId) return;
    try {
      await taskApi.updateIssueAction(taskId, issueId, action);
      message.success('操作成功');
      fetchTask();
    } catch {
      message.error('操作失败');
    }
  };

  const handleBatchAction = async (action: IssueAction) => {
    if (!taskId || selectedRowKeys.length === 0) return;
    try {
      await taskApi.batchUpdateIssueAction(taskId, selectedRowKeys, action);
      message.success(`已批量${actionConfig[action].label} ${selectedRowKeys.length} 个问题`);
      setSelectedRowKeys([]);
      fetchTask();
    } catch {
      message.error('批量操作失败');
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

  const filteredIssues = useMemo(() => {
    if (!task) return [];
    return task.issues.filter((issue) => {
      if (categoryFilter && issue.category !== categoryFilter) return false;
      if (severityFilter && issue.severity !== severityFilter) return false;
      return true;
    });
  }, [task, categoryFilter, severityFilter]);

  const columns = [
    {
      title: '严重程度',
      dataIndex: 'severity',
      key: 'severity',
      width: 100,
      render: (severity: IssueSeverity) => {
        const config = severityConfig[severity];
        return <Tag color={config.color} icon={config.icon}>{config.label}</Tag>;
      },
    },
    {
      title: '分类',
      dataIndex: 'category',
      key: 'category',
      width: 100,
      render: (cat: IssueCategory) => <Tag>{categoryLabels[cat] || cat}</Tag>,
    },
    {
      title: '原始文本',
      dataIndex: 'original_text',
      key: 'original_text',
      width: 150,
      render: (text: string) => (
        <Text type="danger" style={{ fontWeight: 500 }}>
          {text.length > 30 ? text.slice(0, 30) + '...' : text}
        </Text>
      ),
    },
    {
      title: '建议修改',
      dataIndex: 'suggested_text',
      key: 'suggested_text',
      width: 150,
      render: (text: string | null) =>
        text ? (
          <Text type="success" style={{ fontWeight: 500 }}>
            {text.length > 30 ? text.slice(0, 30) + '...' : text}
          </Text>
        ) : (
          <Text type="secondary">-</Text>
        ),
    },
    {
      title: '问题描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (desc: string) => (
        <Tooltip title={desc}>
          <span>{desc}</span>
        </Tooltip>
      ),
    },
    {
      title: '位置',
      key: 'position',
      width: 80,
      render: (_: unknown, record: ProofreadIssue) =>
        record.line_number ? `第${record.line_number}行` : '-',
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      key: 'confidence',
      width: 80,
      render: (val: number) => `${Math.round(val * 100)}%`,
    },
    {
      title: '状态',
      dataIndex: 'action',
      key: 'action',
      width: 90,
      render: (action: IssueAction) => {
        const config = actionConfig[action];
        return <Tag color={config.color}>{config.label}</Tag>;
      },
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_: unknown, record: ProofreadIssue) => (
        <Space size="small">
          <Tooltip title="采纳建议">
            <Button
              type="link"
              size="small"
              icon={<CheckOutlined />}
              onClick={() => handleAction(record.id, 'accepted')}
              disabled={record.action === 'accepted'}
            />
          </Tooltip>
          <Tooltip title="忽略">
            <Button
              type="link"
              size="small"
              icon={<StopOutlined />}
              onClick={() => handleAction(record.id, 'ignored')}
              disabled={record.action === 'ignored'}
            />
          </Tooltip>
          <Tooltip title="标记误报">
            <Button
              type="link"
              size="small"
              icon={<WarningOutlined />}
              onClick={() => handleAction(record.id, 'false_positive')}
              disabled={record.action === 'false_positive'}
            />
          </Tooltip>
        </Space>
      ),
    },
  ];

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
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/tasks')}>
          返回列表
        </Button>
      </Space>

      {/* 任务概览 */}
      <Card style={{ marginBottom: 16 }}>
        <Row gutter={24}>
          <Col span={6}>
            <Statistic title="总问题数" value={task.total_issues} />
          </Col>
          <Col span={6}>
            <Statistic
              title="错误"
              value={task.error_count}
              valueStyle={{ color: '#ff4d4f' }}
              prefix={<CloseCircleOutlined />}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="警告"
              value={task.warning_count}
              valueStyle={{ color: '#faad14' }}
              prefix={<ExclamationCircleOutlined />}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="进度"
              value={Math.round(task.progress)}
              suffix="%"
            />
          </Col>
        </Row>
        {task.status === 'processing' && (
          <Progress percent={Math.round(task.progress)} status="active" style={{ marginTop: 16 }} />
        )}
      </Card>

      {/* 任务信息 */}
      <Card style={{ marginBottom: 16 }} size="small">
        <Descriptions column={3} size="small">
          <Descriptions.Item label="任务ID">
            <Text copyable style={{ fontFamily: 'monospace' }}>{task.id}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="状态">
            <Tag color={task.status === 'completed' ? 'success' : task.status === 'failed' ? 'error' : 'processing'}>
              {task.status}
            </Tag>
          </Descriptions.Item>
          <Descriptions.Item label="创建时间">
            {dayjs(task.created_at).format('YYYY-MM-DD HH:mm:ss')}
          </Descriptions.Item>
          {task.started_at && (
            <Descriptions.Item label="开始时间">
              {dayjs(task.started_at).format('YYYY-MM-DD HH:mm:ss')}
            </Descriptions.Item>
          )}
          {task.completed_at && (
            <Descriptions.Item label="完成时间">
              {dayjs(task.completed_at).format('YYYY-MM-DD HH:mm:ss')}
            </Descriptions.Item>
          )}
          {task.error_message && (
            <Descriptions.Item label="错误信息" span={3}>
              <Text type="danger">{task.error_message}</Text>
            </Descriptions.Item>
          )}
        </Descriptions>
      </Card>

      {/* 问题列表 */}
      <Card
        title={
          <Space>
            <span>校对问题列表</span>
            <Badge count={filteredIssues.length} style={{ backgroundColor: '#1890ff' }} />
          </Space>
        }
        extra={
          <Space>
            <Select
              placeholder="分类筛选"
              allowClear
              style={{ width: 130 }}
              value={categoryFilter}
              onChange={setCategoryFilter}
              options={Object.entries(categoryLabels).map(([k, v]) => ({ value: k, label: v }))}
            />
            <Select
              placeholder="严重程度"
              allowClear
              style={{ width: 120 }}
              value={severityFilter}
              onChange={setSeverityFilter}
              options={Object.entries(severityConfig).map(([k, v]) => ({ value: k, label: v.label }))}
            />
            {task.status === 'completed' && (
              <Popconfirm title="确认所有校对结果？" onConfirm={handleConfirm}>
                <Button type="primary" icon={<SafetyCertificateOutlined />}>
                  确认结果
                </Button>
              </Popconfirm>
            )}
          </Space>
        }
      >
        {selectedRowKeys.length > 0 && (
          <div style={{ marginBottom: 16, padding: '8px 16px', background: '#e6f7ff', borderRadius: 4 }}>
            <Space>
              <span>已选择 {selectedRowKeys.length} 项</span>
              <Button size="small" type="primary" onClick={() => handleBatchAction('accepted')}>
                批量采纳
              </Button>
              <Button size="small" onClick={() => handleBatchAction('ignored')}>
                批量忽略
              </Button>
              <Button size="small" danger onClick={() => handleBatchAction('false_positive')}>
                批量标记误报
              </Button>
              <Button size="small" type="link" onClick={() => setSelectedRowKeys([])}>
                取消选择
              </Button>
            </Space>
          </div>
        )}

        <Table
          rowKey="id"
          columns={columns}
          dataSource={filteredIssues}
          rowSelection={{
            selectedRowKeys,
            onChange: (keys) => setSelectedRowKeys(keys as string[]),
          }}
          pagination={{
            pageSize: 20,
            showTotal: (total) => `共 ${total} 个问题`,
            showSizeChanger: true,
          }}
          scroll={{ x: 1200 }}
          rowClassName={(record) => `issue-${record.severity}`}
        />
      </Card>
    </div>
  );
}
