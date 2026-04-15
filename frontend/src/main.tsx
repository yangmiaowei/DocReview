import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider, theme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import App from './App';
import './styles/global.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: '#409eff',
          colorInfo: '#409eff',
          borderRadius: 10,
          colorBgLayout: '#f5f7fb',
          colorBgContainer: '#ffffff',
          colorBorderSecondary: '#e7edf7',
          colorTextHeading: '#1f2d3d',
        },
        components: {
          Layout: {
            siderBg: '#ffffff',
            bodyBg: '#f5f7fb',
            headerBg: '#ffffff',
          },
          Menu: {
            itemBg: '#ffffff',
            itemColor: '#4a5a6a',
            itemSelectedBg: '#ecf5ff',
            itemSelectedColor: '#409eff',
            itemHoverBg: '#f5faff',
            itemHoverColor: '#409eff',
          },
          Card: {
            borderRadiusLG: 12,
          },
          Table: {
            headerBg: '#f7faff',
            rowHoverBg: '#f5faff',
          },
          Button: {
            borderRadius: 8,
            primaryShadow: 'none',
          },
        },
        algorithm: theme.defaultAlgorithm,
      }}
    >
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </ConfigProvider>
  </React.StrictMode>,
);
