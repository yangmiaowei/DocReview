import { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Switch,
  Tag,
  message,
  Typography,
  Space,
  Tooltip,
  Badge,
} from 'antd';
import {
  RobotOutlined,
  ToolOutlined,
} from '@ant-design/icons';

import { pluginApi } from '../services/api';
import type { PluginConfig } from '../types';

const { Title, Paragraph } = Typography;

export default function PluginPage() {
  const [plugins, setPlugins] = useState<PluginConfig[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchPlugins = async () => {
    setLoading(true);
    try {
      const res = await pluginApi.list();
      setPlugins(res.plugins);
    } catch {
      message.error('加载插件列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPlugins();
  }, []);

  const handleToggle = async (pluginName: string, enabled: boolean) => {
    try {
      await pluginApi.update(pluginName, { enabled });
      message.success(`${enabled ? '启用' : '禁用'}成功`);
      fetchPlugins();
    } catch {
      message.error('操作失败');
    }
  };

  const columns = [
    {
      title: '插件名称',
      dataIndex: 'display_name',
      key: 'display_name',
      width: 160,
      render: (name: string, record: PluginConfig) => (
        <Space>
          {record.plugin_name.startsWith('knowledge') ||
          record.plugin_name.startsWith('collocation') ||
          record.plugin_name.startsWith('political') ||
          record.plugin_name.startsWith('ideology') ? (
            <RobotOutlined style={{ color: '#722ed1' }} />
          ) : (
            <ToolOutlined style={{ color: '#1890ff' }} />
          )}
          <span style={{ fontWeight: 500 }}>{name}</span>
        </Space>
      ),
    },
    {
      title: '标识',
      dataIndex: 'plugin_name',
      key: 'plugin_name',
      width: 140,
      render: (name: string) => (
        <Tag style={{ fontFamily: 'monospace' }}>{name}</Tag>
      ),
    },
    {
      title: '类型',
      key: 'type',
      width: 100,
      render: (_: unknown, record: PluginConfig) => {
        const isAI = ['knowledge', 'collocation', 'political', 'ideology'].includes(record.plugin_name);
        return isAI ? (
          <Tag color="purple">AI 校对</Tag>
        ) : (
          <Tag color="blue">规则校对</Tag>
        );
      },
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      width: 80,
      render: (priority: number) => (
        <Badge count={priority} style={{ backgroundColor: '#52c41a' }} />
      ),
    },
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      width: 100,
      render: (enabled: boolean, record: PluginConfig) => (
        <Switch
          checked={enabled}
          onChange={(checked) => handleToggle(record.plugin_name, checked)}
          checkedChildren="启用"
          unCheckedChildren="禁用"
        />
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Title level={3} style={{ margin: 0 }}>插件管理</Title>
        <Paragraph type="secondary">
          管理校对插件的启用/禁用状态。插件按优先级顺序执行，优先级越小越先执行。
        </Paragraph>
      </div>

      <Card>
        <Table
          rowKey="plugin_name"
          columns={columns}
          dataSource={plugins}
          loading={loading}
          pagination={false}
        />
      </Card>
    </div>
  );
}
