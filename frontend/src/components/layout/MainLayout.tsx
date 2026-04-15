import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu, Typography } from 'antd';
import {
  FileTextOutlined,
  UnorderedListOutlined,
  SettingOutlined,
  HomeOutlined,
} from '@ant-design/icons';

const { Content, Sider } = Layout;
const { Title } = Typography;

const menuItems = [
  { key: '/', icon: <HomeOutlined />, label: '文档校对' },
  { key: '/tasks', icon: <UnorderedListOutlined />, label: '任务列表' },
  { key: '/plugins', icon: <SettingOutlined />, label: '插件管理' },
];

export default function MainLayout() {
  const navigate = useNavigate();
  const location = useLocation();

  const selectedKey = location.pathname === '/' ? '/' :
    menuItems.find(item => item.key !== '/' && location.pathname.startsWith(item.key))?.key || '/';

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        width={232}
        style={{
          position: 'fixed',
          left: 0,
          top: 0,
          bottom: 0,
          zIndex: 100,
          borderRight: '1px solid #e7edf7',
          boxShadow: '2px 0 12px rgba(15, 35, 95, 0.04)',
        }}
      >
        <div style={{ padding: '20px 20px 14px', borderBottom: '1px solid #edf2fb' }}>
          <Title level={4} style={{ color: '#1f2d3d', margin: 0, fontSize: 18 }}>
            <FileTextOutlined style={{ marginRight: 8, color: '#409eff' }} />
            DocReview
          </Title>
          <div style={{ color: '#8a9bab', fontSize: 12, marginTop: 6 }}>
            通用文档校对智能体
          </div>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ marginTop: 10, borderInlineEnd: 'none', paddingInline: 10 }}
        />
      </Sider>
      <Layout style={{ marginLeft: 232 }}>
        <Content style={{ padding: 20, minHeight: '100vh' }}>
          <div style={{ maxWidth: 1440, margin: '0 auto' }}>
            <Outlet />
          </div>
        </Content>
      </Layout>
    </Layout>
  );
}
