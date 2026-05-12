/**
 * API 服务层
 */
import axios from 'axios';
import type {
  Document,
  ProofreadTask,
  TaskDetail,
  TaskListResponse,
  ProofreadIssue,
  PluginConfig,
  TaskStatistics,
  IssueAction,
} from '../types';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// ==================== 文档 ====================

export const documentApi = {
  upload: async (file: File): Promise<Document> => {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await api.post<Document>('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    });
    return data;
  },

  get: async (id: string): Promise<Document> => {
    const { data } = await api.get<Document>(`/documents/${id}`);
    return data;
  },

  list: async (skip = 0, limit = 20): Promise<Document[]> => {
    const { data } = await api.get<Document[]>('/documents', {
      params: { skip, limit },
    });
    return data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/documents/${id}`);
  },
};

// ==================== 校对任务 ====================

export const taskApi = {
  create: async (
    documentId: string,
    enabledPlugins?: string[],
  ): Promise<ProofreadTask> => {
    const { data } = await api.post<ProofreadTask>('/tasks', {
      document_id: documentId,
      enabled_plugins: enabledPlugins,
    });
    return data;
  },

  createFromText: async (
    text: string,
    enabledPlugins?: string[],
  ): Promise<ProofreadTask> => {
    const { data } = await api.post<ProofreadTask>('/tasks/text', {
      text,
      enabled_plugins: enabledPlugins,
    });
    return data;
  },

  list: async (
    status?: string,
    skip = 0,
    limit = 20,
  ): Promise<TaskListResponse> => {
    const { data } = await api.get<TaskListResponse>('/tasks', {
      params: { status, skip, limit },
    });
    return data;
  },

  get: async (id: string): Promise<TaskDetail> => {
    const { data } = await api.get<TaskDetail>(`/tasks/${id}`);
    return data;
  },

  confirm: async (id: string): Promise<ProofreadTask> => {
    const { data } = await api.post<ProofreadTask>(`/tasks/${id}/confirm`);
    return data;
  },

  getStatistics: async (id: string): Promise<TaskStatistics> => {
    const { data } = await api.get<TaskStatistics>(
      `/tasks/${id}/statistics`,
    );
    return data;
  },

  getIssues: async (
    taskId: string,
    filters?: {
      category?: string;
      severity?: string;
      action?: string;
    },
  ): Promise<ProofreadIssue[]> => {
    const { data } = await api.get<ProofreadIssue[]>(
      `/tasks/${taskId}/issues`,
      { params: filters },
    );
    return data;
  },

  updateIssueAction: async (
    taskId: string,
    issueId: string,
    action: IssueAction,
    comment?: string,
  ): Promise<ProofreadIssue> => {
    const { data } = await api.put<ProofreadIssue>(
      `/tasks/${taskId}/issues/${issueId}/action`,
      { action, comment },
    );
    return data;
  },

  batchUpdateIssueAction: async (
    taskId: string,
    issueIds: string[],
    action: IssueAction,
    comment?: string,
  ): Promise<{ message: string; updated_count: number }> => {
    const { data } = await api.put(
      `/tasks/${taskId}/issues/batch-action`,
      { issue_ids: issueIds, action, comment },
    );
    return data;
  },

  editIssue: async (
    taskId: string,
    issueId: string,
    editedText: string,
  ): Promise<ProofreadIssue> => {
    const { data } = await api.put<ProofreadIssue>(
      `/tasks/${taskId}/issues/${issueId}/edit`,
      { edited_text: editedText },
    );
    return data;
  },

  exportDocument: async (taskId: string): Promise<Blob> => {
    const { data } = await api.get(`/tasks/${taskId}/export`, {
      responseType: 'blob',
    });
    return data;
  },

  delete: async (taskId: string): Promise<void> => {
    await api.delete(`/tasks/${taskId}`);
  },
};

// ==================== 插件 ====================

export const pluginApi = {
  list: async (): Promise<{ plugins: PluginConfig[] }> => {
    const { data } = await api.get<{ plugins: PluginConfig[] }>('/plugins');
    return data;
  },

  get: async (name: string): Promise<PluginConfig> => {
    const { data } = await api.get<PluginConfig>(`/plugins/${name}`);
    return data;
  },

  update: async (
    name: string,
    config: {
      enabled?: boolean;
      priority?: number;
      config?: Record<string, unknown>;
    },
  ): Promise<PluginConfig> => {
    const { data } = await api.put<PluginConfig>(`/plugins/${name}`, config);
    return data;
  },
};

// ==================== SSE ====================

export const createSSEConnection = (
  taskId: string,
  onProgress: (data: {
    progress: number;
    message: string;
    type?: string;
  }) => void,
  onError?: (error: Event) => void,
): EventSource => {
  const eventSource = new EventSource(
    `/api/v1/sse/tasks/${taskId}/progress`,
  );

  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onProgress(data);

      if (data.type === 'completed' || data.progress >= 100) {
        eventSource.close();
      }
    } catch {
      // 心跳或非 JSON 消息
    }
  };

  eventSource.onerror = (error) => {
    onError?.(error);
    eventSource.close();
  };

  return eventSource;
};

export default api;
