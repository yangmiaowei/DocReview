import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card,
  Upload,
  Button,
  Input,
  message,
  Tabs,
  Progress,
  Typography,
} from 'antd';
import {
  UploadOutlined,
  EditOutlined,
  FileTextOutlined,
  RocketOutlined,
  InboxOutlined,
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

  const handleUpload = async (file: UploadFile) => {
    if (!file.originFileObj) return;

    setUploading(true);
    setProgress(0);
    setProgressMessage('上传中...');

    try {
      const doc = await documentApi.upload(file.originFileObj);
      setProgressMessage('创建校对任务...');

      const task = await taskApi.create(
        doc.id,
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
      const errorMsg = err instanceof Error ? err.message : '上传失败';
      message.error(errorMsg);
      setUploading(false);
    }
  };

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
        <div className="home-page__tab-pane">
          <Upload.Dragger
            className="home-page__uploader"
            accept=".docx,.pdf,.txt,.md"
            maxCount={1}
            beforeUpload={(file) => {
              handleUpload({ originFileObj: file } as UploadFile);
              return false;
            }}
            disabled={uploading}
            showUploadList={false}
          >
            <div className="home-page__upload-icon">
              <InboxOutlined />
            </div>
            <p className="home-page__upload-title">点击或拖拽文件到此区域上传</p>
            <p className="home-page__upload-desc">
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
        <div className="home-page__tab-pane">
          <TextArea
            rows={12}
            placeholder="请输入或粘贴待校对的文本内容..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={100000}
            showCount
            className="home-page__textarea"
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
    <div className="home-page">
      <div className="home-page__hero">
        <div className="home-page__hero-main">
          <div className="home-page__hero-badge">
            <FileTextOutlined /> 文档校对工作台
          </div>
          <Title level={2} style={{ marginBottom: 12 }}>通用文档校对</Title>
          <Paragraph className="home-page__hero-desc">
            结合传统 NLP 校对能力与大模型内容理解能力，提供更完整的文档质量检查与结果输出。
          </Paragraph>
        </div>
      </div>

      <Card className="home-page__main-card" bordered={false}>
        <Tabs
          activeKey={activeTab}
          onChange={(key) => {
            setActiveTab(key);
            loadPlugins();
          }}
          items={tabItems}
        />

        {(uploading || submitting) && (
          <div className="home-page__progress-wrap">
            <Progress percent={Math.round(progress)} status="active" />
            <div className="home-page__progress-text">{progressMessage}</div>
          </div>
        )}
      </Card>
    </div>
  );
}
