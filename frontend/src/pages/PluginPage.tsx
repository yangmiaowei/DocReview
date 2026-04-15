import { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Switch,
  Tag,
  message,
  Typography,
  Space,
  Badge,
  Row,
  Col,
  Statistic,
} from 'antd';
import {
  RobotOutlined,
  ToolOutlined,
  AppstoreOutlined,
  CheckCircleOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';

import { pluginApi } from '../services/api';
import type { PluginConfig } from '../types';

const { Title, Paragraph, Text } = Typography;

const aiPluginPrefixes = ['knowledge', 'collocation', 'political', 'ideology'];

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

  const enabledCount = plugins.filter((plugin) => plugin.enabled).length;
  const aiCount = plugins.filter((plugin) => aiPluginPrefixes.includes(plugin.plugin_name)).length;

  const columns = [
    {
      title: '插件名称',
      dataIndex: 'display_name',
      key: 'display_name',
      width: 200,
      render: (name: string, record: PluginConfig) => {
        const isAI = aiPluginPrefixes.includes(record.plugin_name);
        return (
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 10,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: isAI ? 'linear-gradient(135deg, #f3e8ff 0%, #ede9fe 100%)' : 'linear-gradient(135deg, #e8f3ff 0%, #eef7ff 100%)',
                color: isAI ? '#7c3aed' : '#409eff',
                boxShadow: isAI ? '0 6px 14px rgba(124, 58, 237, 0.10)' : '0 6px 14px rgba(64, 158, 255, 0.10)',
                flexShrink: 0,
                fontSize: 15,
              }}
            >
              {isAI ? <RobotOutlined /> : <ToolOutlined />}
            </div>
            <div style={{ fontWeight: 600, color: '#1f2d3d', fontSize: 13 }}>{name}</div>
          </div>
        );
      },
    },
    {
      title: '标识',
      dataIndex: 'plugin_name',
      key: 'plugin_name',
      width: 150,
      render: (name: string) => (
        <Tag
          style={{
            fontFamily: 'monospace',
            paddingInline: 8,
            borderRadius: 999,
            borderColor: '#d9e7fb',
            color: '#52657a',
            background: '#f7fbff',
            fontSize: 12,
            lineHeight: '20px',
          }}
        >
          {name}
        </Tag>
      ),
    },
    {
      title: '类型',
      key: 'type',
      width: 96,
      render: (_: unknown, record: PluginConfig) => {
        const isAI = aiPluginPrefixes.includes(record.plugin_name);
        return isAI ? (
          <Tag color="purple" style={{ borderRadius: 999, paddingInline: 8, fontSize: 12 }}>AI 校对</Tag>
        ) : (
          <Tag color="blue" style={{ borderRadius: 999, paddingInline: 8, fontSize: 12 }}>规则校对</Tag>
        );
      },
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (description?: string) => (
        <Text style={{ color: '#5f7285', fontSize: 12 }}>{description || '暂无描述'}</Text>
      ),
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      width: 110,
      render: (priority: number) => (
        <Badge
          count={priority}
          style={{
            backgroundColor: '#e8f7ee',
            color: '#21a366',
            boxShadow: 'none',
            minWidth: 28,
            height: 28,
            lineHeight: '28px',
            borderRadius: 14,
          }}
        />
      ),
    },
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      width: 110,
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
    <div className="plugin-page">
      <div className="plugin-page__hero">
        <div>
          <Space size={12} align="center" style={{ marginBottom: 10 }}>
            <div className="plugin-page__hero-icon">
              <AppstoreOutlined />
            </div>
            <div>
              <Title level={3} style={{ margin: 0 }}>插件管理</Title>
              <Paragraph type="secondary" style={{ margin: '8px 0 0' }}>
                管理校对插件的启用状态与执行顺序，构建更稳定的智能审核能力组合。
              </Paragraph>
            </div>
          </Space>
        </div>
      </div>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24} md={8}>
          <Card className="plugin-page__stat-card" bordered={false}>
            <Statistic title="插件总数" value={plugins.length} prefix={<AppstoreOutlined style={{ color: '#409eff' }} />} />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card className="plugin-page__stat-card" bordered={false}>
            <Statistic title="已启用" value={enabledCount} prefix={<CheckCircleOutlined style={{ color: '#21a366' }} />} />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card className="plugin-page__stat-card" bordered={false}>
            <Statistic title="AI能力插件" value={aiCount} prefix={<ThunderboltOutlined style={{ color: '#7c3aed' }} />} />
          </Card>
        </Col>
      </Row>

      <Card className="plugin-page__table-card" bordered={false}>
        <Table
          rowKey="plugin_name"
          columns={columns}
          dataSource={plugins}
          loading={loading}
          pagination={false}
          size="middle"
        />
      </Card>
    </div>
  );
}
