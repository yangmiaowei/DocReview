import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card,
  Upload,
  Button,
  Input,
  Space,
  message,
  Tabs,
  Progress,
  Checkbox,
  Row,
  Col,
  Typography,
  Divider,
  Alert,
} from 'antd';
import {
  UploadOutlined,
  EditOutlined,
  FileTextOutlined,
  RocketOutlined,
} from '@ant-design/icons';
import type { UploadFile } from 'antd/es/upload/interface';

import { documentApi, taskApi, pluginApi, createSSEConnection } from '../services/api';
import type { PluginConfig } from '../types';

const { TextArea } = Input;
const { Title, Paragraph } = Typography;

export default function HomePage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('upload');
  const [text, setText] = useState('');
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [progress, setProgress] = useState(0);
  const [progressMessage, setProgressMessage] = useState('');
  const [plugins, setPlugins] = useState<PluginConfig[]>([]);
  const [selectedPlugins, setSelectedPlugins] = useState<string[]>([]);
  const [pluginsLoaded, setPluginsLoaded] = useState(false);

  const loadPlugins = useCallback(async () => {
    if (pluginsLoaded) return;
    try {
      const res = await pluginApi.list();
      setPlugins(res.plugins);
      setSelectedPlugins(res.plugins.filter(p => p.enabled).map(p => p.plugin_name));
      setPluginsLoaded(true);
    } catch {
      message.error('加载插件列表失败');
    }
  }, [pluginsLoaded]);

  // 文件上传校对
  const handleUpload = async (file: UploadFile) => {
    if (!file.originFileObj) return;

    setUploading(true);
    setProgress(0);
    setProgressMessage('上传中...');

    try {
      // 上传文档
      const doc = await documentApi.upload(file.originFileObj);
      setProgressMessage('创建校对任务...');

      // 创建校对任务
      const task = await taskApi.create(
        doc.id,
        selectedPlugins.length > 0 ? selectedPlugins : undefined,
      );

      // SSE 监听进度
      setProgressMessage('校对中...');
      createSSEConnection(
        task.id,
        (data) => {
          setProgress(data.progress || 0);
          setProgressMessage(data.message || '校对中...');
          if (data.type === 'completed' || data.progress >= 100) {
            message.success('校对完成！');
            navigate(`/tasks/${task.id}`);
          }
        },
        () => {
          // SSE 错误后轮询检查
          setTimeout(() => navigate(`/tasks/${task.id}`), 2000);
        },
      );
    } catch (err: unknown) {
      const errorMsg = err instanceof Error ? err.message : '上传失败';
      message.error(errorMsg);
      setUploading(false);
    }
  };

  // 文本直接校对
  const handleTextProofread = async () => {
    if (!text.trim()) {
      message.warning('请输入待校对文本');
      return;
    }

    setSubmitting(true);
    setProgress(0);
    setProgressMessage('创建校对任务...');

    try {
      const task = await taskApi.createFromText(
        text,
        selectedPlugins.length > 0 ? selectedPlugins : undefined,
      );

      setProgressMessage('校对中...');
      createSSEConnection(
        task.id,
        (data) => {
          setProgress(data.progress || 0);
          setProgressMessage(data.message || '校对中...');
          if (data.type === 'completed' || data.progress >= 100) {
            message.success('校对完成！');
            navigate(`/tasks/${task.id}`);
          }
        },
        () => {
          setTimeout(() => navigate(`/tasks/${task.id}`), 2000);
        },
      );
    } catch (err: unknown) {
      const errorMsg = err instanceof Error ? err.message : '校对失败';
      message.error(errorMsg);
      setSubmitting(false);
    }
  };

  const tabItems = [
    {
      key: 'upload',
      label: (
        <span>
          <UploadOutlined /> 上传文档
        </span>
      ),
      children: (
        <div>
          <Upload.Dragger
            accept=".docx,.pdf,.txt,.md"
            maxCount={1}
            beforeUpload={(file) => {
              handleUpload({ originFileObj: file } as UploadFile);
              return false;
            }}
            disabled={uploading}
            showUploadList={false}
          >
            <p style={{ fontSize: 48, color: '#1890ff' }}>
              <UploadOutlined />
            </p>
            <p style={{ fontSize: 16 }}>点击或拖拽文件到此区域上传</p>
            <p style={{ color: '#999' }}>
              支持 .docx、.pdf、.txt、.md 格式，最大 50MB
            </p>
          </Upload.Dragger>
        </div>
      ),
    },
    {
      key: 'text',
      label: (
        <span>
          <EditOutlined /> 在线输入
        </span>
      ),
      children: (
        <div>
          <TextArea
            rows={12}
            placeholder="请输入或粘贴待校对的文本内容..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={100000}
            showCount
            style={{ marginBottom: 16 }}
          />
          <Button
            type="primary"
            size="large"
            icon={<RocketOutlined />}
            onClick={handleTextProofread}
            loading={submitting}
            disabled={!text.trim()}
            block
          >
            开始校对
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div style={{ maxWidth: 900, margin: '0 auto' }}>
      <div style={{ textAlign: 'center', marginBottom: 32 }}>
        <Title level={2}>
          <FileTextOutlined style={{ marginRight: 8 }} />
          通用文档校对
        </Title>
        <Paragraph type="secondary">
          结合传统 NLP 校对能力和大模型内容理解能力，提供全面的文档质量检查
        </Paragraph>
      </div>

      <Card>
        <Tabs
          activeKey={activeTab}
          onChange={(key) => {
            setActiveTab(key);
            loadPlugins();
          }}
          items={tabItems}
        />

        {(uploading || submitting) && (
          <div style={{ marginTop: 24 }}>
            <Progress percent={Math.round(progress)} status="active" />
            <div style={{ textAlign: 'center', color: '#666', marginTop: 8 }}>
              {progressMessage}
            </div>
          </div>
        )}
      </Card>

      {pluginsLoaded && (
        <Card title="校对插件配置" style={{ marginTop: 16 }} size="small">
          <Alert
            message="选择需要启用的校对维度，取消勾选可跳过对应检查以加快速度"
            type="info"
            showIcon
            style={{ marginBottom: 16 }}
          />
          <Checkbox.Group
            value={selectedPlugins}
            onChange={(values) => setSelectedPlugins(values as string[])}
            style={{ width: '100%' }}
          >
            <Row gutter={[16, 12]}>
              {plugins.map((plugin) => (
                <Col span={12} key={plugin.plugin_name}>
                  <Checkbox value={plugin.plugin_name}>
                    <span style={{ fontWeight: 500 }}>{plugin.display_name}</span>
                    {plugin.description && (
                      <div style={{ color: '#999', fontSize: 12, marginLeft: 24 }}>
                        {plugin.description}
                      </div>
                    )}
                  </Checkbox>
                </Col>
              ))}
            </Row>
          </Checkbox.Group>
        </Card>
      )}
    </div>
  );
}
