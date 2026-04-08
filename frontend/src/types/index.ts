/**
 * API 类型定义
 */

export type TaskStatus = 'pending' | 'processing' | 'completed' | 'confirmed' | 'failed';
export type IssueSeverity = 'error' | 'warning' | 'info' | 'suggestion';
export type IssueCategory =
  | 'typo'
  | 'grammar'
  | 'word_order'
  | 'punctuation'
  | 'sensitive_word'
  | 'knowledge'
  | 'collocation'
  | 'political'
  | 'ideology';
export type IssueAction = 'pending' | 'accepted' | 'ignored' | 'false_positive' | 'edited';

export interface Document {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  char_count: number;
  created_at: string;
  content?: string;
}

export interface ProofreadTask {
  id: string;
  document_id: string;
  status: TaskStatus;
  enabled_plugins: string[] | null;
  progress: number;
  total_issues: number;
  error_count: number;
  warning_count: number;
  celery_task_id: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
}

export interface ProofreadIssue {
  id: string;
  task_id: string;
  category: IssueCategory;
  severity: IssueSeverity;
  position_start: number | null;
  position_end: number | null;
  line_number: number | null;
  context: string | null;
  original_text: string;
  suggested_text: string | null;
  description: string;
  rule_id: string | null;
  plugin_name: string;
  confidence: number;
  action: IssueAction;
  user_comment: string | null;
  edited_text: string | null;
  created_at: string;
}

export interface TaskDetail extends ProofreadTask {
  document_content?: string;
  issues: ProofreadIssue[];
}

export interface TaskListResponse {
  total: number;
  items: ProofreadTask[];
}

export interface PluginConfig {
  plugin_name: string;
  display_name: string;
  enabled: boolean;
  priority: number;
  config: Record<string, unknown> | null;
  description: string | null;
}

export interface TaskStatistics {
  total_tasks: number;
  completed_tasks: number;
  total_issues: number;
  issues_by_category: Record<string, number>;
  issues_by_severity: Record<string, number>;
  accepted_count: number;
  ignored_count: number;
  false_positive_count: number;
}

export interface HealthResponse {
  status: string;
  version: string;
  database: string;
  redis: string;
  celery: string;
}
