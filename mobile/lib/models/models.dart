/// DocReview 数据模型定义
/// 与后端 API 的数据结构一一对应

// ==================== 枚举类型 ====================

/// 校对任务状态
enum TaskStatus {
  pending('pending', '待处理'),
  processing('processing', '校对中'),
  completed('completed', '已完成'),
  confirmed('confirmed', '已确认'),
  failed('failed', '失败');

  final String value;
  final String label;
  const TaskStatus(this.value, this.label);

  static TaskStatus fromValue(String value) {
    return TaskStatus.values.firstWhere(
      (e) => e.value == value,
      orElse: () => TaskStatus.pending,
    );
  }
}

/// 问题严重程度
enum IssueSeverity {
  error('error', '错误', '必须修改'),
  warning('warning', '警告', '建议修改'),
  info('info', '信息', '可选修改'),
  suggestion('suggestion', '建议', '风格优化');

  final String value;
  final String label;
  final String description;
  const IssueSeverity(this.value, this.label, this.description);

  static IssueSeverity fromValue(String value) {
    return IssueSeverity.values.firstWhere(
      (e) => e.value == value,
      orElse: () => IssueSeverity.info,
    );
  }
}

/// 问题分类
enum IssueCategory {
  typo('typo', '字词纠错'),
  grammar('grammar', '语法检查'),
  wordOrder('word_order', '语序调整'),
  punctuation('punctuation', '标点规范'),
  sensitiveWord('sensitive_word', '敏感词'),
  knowledge('knowledge', '知识错误'),
  collocation('collocation', '固定搭配'),
  political('political', '政治差错'),
  ideology('ideology', '意识形态');

  final String value;
  final String label;
  const IssueCategory(this.value, this.label);

  static IssueCategory fromValue(String value) {
    return IssueCategory.values.firstWhere(
      (e) => e.value == value,
      orElse: () => IssueCategory.typo,
    );
  }
}

/// 用户对问题的操作
enum IssueAction {
  pending('pending', '待处理'),
  accepted('accepted', '已采纳'),
  ignored('ignored', '已忽略'),
  falsePositive('false_positive', '误报');

  final String value;
  final String label;
  const IssueAction(this.value, this.label);

  static IssueAction fromValue(String value) {
    return IssueAction.values.firstWhere(
      (e) => e.value == value,
      orElse: () => IssueAction.pending,
    );
  }
}

// ==================== 数据模型 ====================

/// 文档上传响应
class Document {
  final String id;
  final String filename;
  final String fileType;
  final int fileSize;
  final int charCount;
  final String? content;
  final DateTime createdAt;

  Document({
    required this.id,
    required this.filename,
    required this.fileType,
    required this.fileSize,
    required this.charCount,
    this.content,
    required this.createdAt,
  });

  factory Document.fromJson(Map<String, dynamic> json) {
    return Document(
      id: json['id'] as String,
      filename: json['filename'] as String,
      fileType: json['file_type'] as String,
      fileSize: json['file_size'] as int,
      charCount: json['char_count'] as int,
      content: json['content'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'filename': filename,
        'file_type': fileType,
        'file_size': fileSize,
        'char_count': charCount,
        'content': content,
        'created_at': createdAt.toIso8601String(),
      };
}

/// 校对任务响应
class ProofreadTask {
  final String id;
  final String documentId;
  final TaskStatus status;
  final List<String>? enabledPlugins;
  final double progress;
  final int totalIssues;
  final int errorCount;
  final int warningCount;
  final String? celeryTaskId;
  final DateTime createdAt;
  final DateTime? startedAt;
  final DateTime? completedAt;
  final String? errorMessage;
  final List<ProofreadIssue> issues;

  ProofreadTask({
    required this.id,
    required this.documentId,
    required this.status,
    this.enabledPlugins,
    required this.progress,
    required this.totalIssues,
    required this.errorCount,
    required this.warningCount,
    this.celeryTaskId,
    required this.createdAt,
    this.startedAt,
    this.completedAt,
    this.errorMessage,
    this.issues = const [],
  });

  factory ProofreadTask.fromJson(Map<String, dynamic> json) {
    return ProofreadTask(
      id: json['id'] as String,
      documentId: json['document_id'] as String,
      status: TaskStatus.fromValue(json['status'] as String),
      enabledPlugins: (json['enabled_plugins'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList(),
      progress: (json['progress'] as num).toDouble(),
      totalIssues: json['total_issues'] as int? ?? 0,
      errorCount: json['error_count'] as int? ?? 0,
      warningCount: json['warning_count'] as int? ?? 0,
      celeryTaskId: json['celery_task_id'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
      startedAt: json['started_at'] != null
          ? DateTime.parse(json['started_at'] as String)
          : null,
      completedAt: json['completed_at'] != null
          ? DateTime.parse(json['completed_at'] as String)
          : null,
      errorMessage: json['error_message'] as String?,
      issues: (json['issues'] as List<dynamic>?)
              ?.map((e) =>
                  ProofreadIssue.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'document_id': documentId,
        'status': status.value,
        'enabled_plugins': enabledPlugins,
        'progress': progress,
        'total_issues': totalIssues,
        'error_count': errorCount,
        'warning_count': warningCount,
        'celery_task_id': celeryTaskId,
        'created_at': createdAt.toIso8601String(),
        'started_at': startedAt?.toIso8601String(),
        'completed_at': completedAt?.toIso8601String(),
        'error_message': errorMessage,
      };
}

/// 校对问题
class ProofreadIssue {
  final String id;
  final String taskId;
  final IssueCategory category;
  final IssueSeverity severity;
  final int? positionStart;
  final int? positionEnd;
  final int? lineNumber;
  final String? context;
  final String originalText;
  final String? suggestedText;
  final String description;
  final String? ruleId;
  final String pluginName;
  final double confidence;
  final IssueAction action;
  final String? userComment;
  final DateTime createdAt;

  ProofreadIssue({
    required this.id,
    required this.taskId,
    required this.category,
    required this.severity,
    this.positionStart,
    this.positionEnd,
    this.lineNumber,
    this.context,
    required this.originalText,
    this.suggestedText,
    required this.description,
    this.ruleId,
    required this.pluginName,
    required this.confidence,
    required this.action,
    this.userComment,
    required this.createdAt,
  });

  factory ProofreadIssue.fromJson(Map<String, dynamic> json) {
    return ProofreadIssue(
      id: json['id'] as String,
      taskId: json['task_id'] as String,
      category: IssueCategory.fromValue(json['category'] as String),
      severity: IssueSeverity.fromValue(json['severity'] as String),
      positionStart: json['position_start'] as int?,
      positionEnd: json['position_end'] as int?,
      lineNumber: json['line_number'] as int?,
      context: json['context'] as String?,
      originalText: json['original_text'] as String,
      suggestedText: json['suggested_text'] as String?,
      description: json['description'] as String,
      ruleId: json['rule_id'] as String?,
      pluginName: json['plugin_name'] as String,
      confidence: (json['confidence'] as num).toDouble(),
      action: IssueAction.fromValue(json['action'] as String),
      userComment: json['user_comment'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  ProofreadIssue copyWith({IssueAction? action, String? userComment}) {
    return ProofreadIssue(
      id: id,
      taskId: taskId,
      category: category,
      severity: severity,
      positionStart: positionStart,
      positionEnd: positionEnd,
      lineNumber: lineNumber,
      context: context,
      originalText: originalText,
      suggestedText: suggestedText,
      description: description,
      ruleId: ruleId,
      pluginName: pluginName,
      confidence: confidence,
      action: action ?? this.action,
      userComment: userComment ?? this.userComment,
      createdAt: createdAt,
    );
  }
}

/// 插件配置
class PluginConfig {
  final String pluginName;
  final String displayName;
  bool enabled;
  final int priority;
  final Map<String, dynamic>? config;
  final String? description;

  PluginConfig({
    required this.pluginName,
    required this.displayName,
    required this.enabled,
    required this.priority,
    this.config,
    this.description,
  });

  factory PluginConfig.fromJson(Map<String, dynamic> json) {
    return PluginConfig(
      pluginName: json['plugin_name'] as String,
      displayName: json['display_name'] as String,
      enabled: json['enabled'] as bool,
      priority: json['priority'] as int? ?? 0,
      config: json['config'] as Map<String, dynamic>?,
      description: json['description'] as String?,
    );
  }

  Map<String, dynamic> toJson() => {
        'plugin_name': pluginName,
        'display_name': displayName,
        'enabled': enabled,
        'priority': priority,
        'config': config,
        'description': description,
      };
}

/// 任务列表响应
class TaskListResponse {
  final int total;
  final List<ProofreadTask> items;

  TaskListResponse({required this.total, required this.items});

  factory TaskListResponse.fromJson(Map<String, dynamic> json) {
    return TaskListResponse(
      total: json['total'] as int,
      items: (json['items'] as List<dynamic>)
          .map((e) => ProofreadTask.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

/// 插件列表响应
class PluginListResponse {
  final List<PluginConfig> plugins;

  PluginListResponse({required this.plugins});

  factory PluginListResponse.fromJson(Map<String, dynamic> json) {
    return PluginListResponse(
      plugins: (json['plugins'] as List<dynamic>)
          .map((e) => PluginConfig.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

/// 任务统计
class TaskStatistics {
  final int totalTasks;
  final int completedTasks;
  final int totalIssues;
  final Map<String, int> issuesByCategory;
  final Map<String, int> issuesBySeverity;
  final int acceptedCount;
  final int ignoredCount;
  final int falsePositiveCount;

  TaskStatistics({
    required this.totalTasks,
    required this.completedTasks,
    required this.totalIssues,
    required this.issuesByCategory,
    required this.issuesBySeverity,
    required this.acceptedCount,
    required this.ignoredCount,
    required this.falsePositiveCount,
  });

  factory TaskStatistics.fromJson(Map<String, dynamic> json) {
    return TaskStatistics(
      totalTasks: json['total_tasks'] as int? ?? 0,
      completedTasks: json['completed_tasks'] as int? ?? 0,
      totalIssues: json['total_issues'] as int? ?? 0,
      issuesByCategory: (json['issues_by_category'] as Map<String, dynamic>?)
              ?.map((k, v) => MapEntry(k, v as int)) ??
          {},
      issuesBySeverity: (json['issues_by_severity'] as Map<String, dynamic>?)
              ?.map((k, v) => MapEntry(k, v as int)) ??
          {},
      acceptedCount: json['accepted_count'] as int? ?? 0,
      ignoredCount: json['ignored_count'] as int? ?? 0,
      falsePositiveCount: json['false_positive_count'] as int? ?? 0,
    );
  }
}
