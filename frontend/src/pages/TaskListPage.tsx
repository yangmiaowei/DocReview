import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Table,
  Tag,
  Button,
  Space,
  Select,
  Card,
  Typography,
  message,
  Popconfirm,
} from 'antd';
import {
  EyeOutlined,
  ReloadOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  SyncOutlined,
  CloseCircleOutlined,
  SafetyCertificateOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import dayjs from 'dayjs';

import { taskApi } from '../services/api';
import type { ProofreadTask, TaskStatus } from '../types';

const { Title } = Typography;

const statusConfig: Record<
  TaskStatus,
  { color: string; icon: React.ReactNode; label: string }
> = {
  pending: { color: 'default', icon: <ClockCircleOutlined />, label: '待处理' },
  processing: { color: 'processing', icon: <SyncOutlined spin />, label: '校对中' },
  completed: { color: 'success', icon: <CheckCircleOutlined />, label: '已完成' },
  confirmed: { color: 'blue', icon: <SafetyCertificateOutlined />, label: '已确认' },
  failed: { color: 'error', icon: <CloseCircleOutlined />, label: '失败' },
};

export default function TaskListPage() {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<ProofreadTask[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [page, setPage] = useState(1);
  const pageSize = 15;

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const res = await taskApi.list(statusFilter, (page - 1) * pageSize, pageSize);
      setTasks(res.items);
      setTotal(res.total);
    } catch {
      message.error('加载任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (taskId: string) => {
    try {
      await taskApi.delete(taskId);
      message.success('删除成功');
      fetchTasks();
    } catch {
      message.error('删除失败');
    }
  };

  useEffect(() => {
    fetchTasks();
  }, [page, statusFilter]);

  const columns = [
    {
      title: '任务ID',
      dataIndex: 'id',
      key: 'id',
      width: 120,
      render: (id: string) => (
        <span style={{ fontFamily: 'monospace', fontSize: 12 }}>
          {id.slice(0, 8)}...
        </span>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 120,
      render: (status: TaskStatus) => {
        const config = statusConfig[status];
        return (
          <Tag color={config.color} icon={config.icon}>
            {config.label}
          </Tag>
        );
      },
    },
    {
      title: '进度',
      dataIndex: 'progress',
      key: 'progress',
      width: 100,
      render: (progress: number) => `${Math.round(progress)}%`,
    },
    {
      title: '问题数',
      key: 'issues',
      width: 150,
      render: (_: unknown, record: ProofreadTask) => (
        <Space>
          {record.error_count > 0 && (
            <Tag color="red">错误 {record.error_count}</Tag>
          )}
          {record.warning_count > 0 && (
            <Tag color="orange">警告 {record.warning_count}</Tag>
          )}
          {record.total_issues === 0 && record.status === 'completed' && (
            <Tag color="green">无问题</Tag>
          )}
        </Space>
      ),
    },
    {
      title: '总问题数',
      dataIndex: 'total_issues',
      key: 'total_issues',
      width: 100,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (time: string) => dayjs(time).format('YYYY-MM-DD HH:mm:ss'),
    },
    {
      title: '操作',
      key: 'action',
      width: 140,
      render: (_: unknown, record: ProofreadTask) => (
        <Space>
          <Button
            type="link"
            size="small"
            icon={<EyeOutlined />}
            onClick={() => navigate(`/tasks/${record.id}`)}
          >
            查看
          </Button>
          <Popconfirm
            title="确定删除该任务？"
            description="删除后将无法恢复"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button
              type="link"
              size="small"
              danger
              icon={<DeleteOutlined />}
            >
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={3} style={{ margin: 0 }}>校对任务列表</Title>
        <Space>
          <Select
            placeholder="按状态筛选"
            allowClear
            style={{ width: 140 }}
            value={statusFilter}
            onChange={(v) => { setStatusFilter(v); setPage(1); }}
            options={[
              { value: 'pending', label: '待处理' },
              { value: 'processing', label: '校对中' },
              { value: 'completed', label: '已完成' },
              { value: 'confirmed', label: '已确认' },
              { value: 'failed', label: '失败' },
            ]}
          />
          <Button icon={<ReloadOutlined />} onClick={fetchTasks}>
            刷新
          </Button>
        </Space>
      </div>

      <Card>
        <Table
          rowKey="id"
          columns={columns}
          dataSource={tasks}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            onChange: setPage,
            showTotal: (t) => `共 ${t} 条`,
          }}
        />
      </Card>
    </div>
  );
}
