import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_service.dart';
import '../models/models.dart';

class TaskDetailScreen extends StatefulWidget {
  final String taskId;
  const TaskDetailScreen({super.key, required this.taskId});
  @override
  State<TaskDetailScreen> createState() => _TaskDetailScreenState();
}

class _TaskDetailScreenState extends State<TaskDetailScreen> {
  ProofreadTask? _task;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _fetchTask();
  }

  Future<void> _fetchTask() async {
    setState(() => _loading = true);
    try {
      final api = context.read<ApiService>();
      final task = await api.getTaskDetail(widget.taskId);
      setState(() => _task = task);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('加载失败: $e')));
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _handleAction(ProofreadIssue issue, IssueAction action) async {
    try {
      final api = context.read<ApiService>();
      await api.updateIssueAction(taskId: widget.taskId, issueId: issue.id, action: action);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${action.label}成功')));
      _fetchTask();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('操作失败: $e')));
    }
  }

  Future<void> _confirmTask() async {
    try {
      final api = context.read<ApiService>();
      await api.confirmTask(widget.taskId);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('任务已确认')));
      _fetchTask();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('确认失败: $e')));
    }
  }

  Color _severityColor(IssueSeverity s) {
    switch (s) {
      case IssueSeverity.error: return Colors.red;
      case IssueSeverity.warning: return Colors.orange;
      case IssueSeverity.info: return Colors.blue;
      case IssueSeverity.suggestion: return Colors.green;
    }
  }

  IconData _severityIcon(IssueSeverity s) {
    switch (s) {
      case IssueSeverity.error: return Icons.cancel;
      case IssueSeverity.warning: return Icons.warning_amber;
      case IssueSeverity.info: return Icons.info_outline;
      case IssueSeverity.suggestion: return Icons.lightbulb_outline;
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return Scaffold(
        appBar: AppBar(title: const Text('任务详情')),
        body: const Center(child: CircularProgressIndicator()),
      );
    }
    if (_task == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('任务详情')),
        body: const Center(child: Text('任务不存在')),
      );
    }

    final task = _task!;
    return Scaffold(
      appBar: AppBar(
        title: const Text('校对结果'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _fetchTask),
          if (task.status == TaskStatus.completed)
            TextButton.icon(
              onPressed: _confirmTask,
              icon: const Icon(Icons.verified, color: Colors.white),
              label: const Text('确认', style: TextStyle(color: Colors.white)),
            ),
        ],
      ),
      body: Column(children: [
        // 统计卡片
        Container(
          padding: const EdgeInsets.all(16),
          color: Theme.of(context).colorScheme.surfaceContainerHighest,
          child: Row(children: [
            _StatCard('总问题', '${task.totalIssues}', Colors.blue),
            _StatCard('错误', '${task.errorCount}', Colors.red),
            _StatCard('警告', '${task.warningCount}', Colors.orange),
            _StatCard('进度', '${task.progress.round()}%', Colors.green),
          ]),
        ),
        if (task.status == TaskStatus.processing)
          LinearProgressIndicator(value: task.progress / 100),
        // 问题列表
        Expanded(
          child: task.issues.isEmpty
              ? Center(
                  child: Column(mainAxisSize: MainAxisSize.min, children: [
                    Icon(task.status == TaskStatus.processing ? Icons.hourglass_top : Icons.check_circle,
                        size: 64, color: Colors.grey),
                    const SizedBox(height: 8),
                    Text(task.status == TaskStatus.processing ? '校对中...' : '未发现问题',
                        style: const TextStyle(color: Colors.grey, fontSize: 16)),
                  ]),
                )
              : ListView.builder(
                  itemCount: task.issues.length,
                  itemBuilder: (ctx, i) {
                    final issue = task.issues[i];
                    return Card(
                      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                      child: ExpansionTile(
                        leading: Icon(_severityIcon(issue.severity), color: _severityColor(issue.severity)),
                        title: Row(children: [
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(
                              color: _severityColor(issue.severity).withAlpha(25),
                              borderRadius: BorderRadius.circular(4)),
                            child: Text(issue.severity.label, style: TextStyle(fontSize: 11, color: _severityColor(issue.severity))),
                          ),
                          const SizedBox(width: 8),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(color: Colors.grey.shade200, borderRadius: BorderRadius.circular(4)),
                            child: Text(issue.category.label, style: const TextStyle(fontSize: 11)),
                          ),
                          if (issue.action != IssueAction.pending) ...[
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(color: Colors.teal.shade50, borderRadius: BorderRadius.circular(4)),
                              child: Text(issue.action.label, style: TextStyle(fontSize: 11, color: Colors.teal.shade700)),
                            ),
                          ],
                        ]),
                        subtitle: Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Text(issue.description, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13)),
                        ),
                        children: [
                          Padding(
                            padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                              Row(children: [
                                const Text('原文: ', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                                Expanded(child: Text(issue.originalText, style: const TextStyle(color: Colors.red, fontSize: 13))),
                              ]),
                              if (issue.suggestedText != null) ...[
                                const SizedBox(height: 4),
                                Row(children: [
                                  const Text('建议: ', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                                  Expanded(child: Text(issue.suggestedText!, style: const TextStyle(color: Colors.green, fontSize: 13))),
                                ]),
                              ],
                              if (issue.lineNumber != null) ...[
                                const SizedBox(height: 4),
                                Text('位置: 第${issue.lineNumber}行  置信度: ${(issue.confidence * 100).round()}%',
                                    style: const TextStyle(fontSize: 12, color: Colors.grey)),
                              ],
                              const SizedBox(height: 8),
                              Row(mainAxisAlignment: MainAxisAlignment.end, children: [
                                TextButton.icon(
                                  onPressed: issue.action == IssueAction.accepted ? null : () => _handleAction(issue, IssueAction.accepted),
                                  icon: const Icon(Icons.check, size: 18), label: const Text('采纳')),
                                TextButton.icon(
                                  onPressed: issue.action == IssueAction.ignored ? null : () => _handleAction(issue, IssueAction.ignored),
                                  icon: const Icon(Icons.block, size: 18), label: const Text('忽略')),
                                TextButton.icon(
                                  onPressed: issue.action == IssueAction.falsePositive ? null : () => _handleAction(issue, IssueAction.falsePositive),
                                  icon: const Icon(Icons.flag, size: 18), label: const Text('误报')),
                              ]),
                            ]),
                          ),
                        ],
                      ),
                    );
                  },
                ),
        ),
      ]),
    );
  }
}

class _StatCard extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  const _StatCard(this.label, this.value, this.color);

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(children: [
        Text(value, style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold, color: color)),
        const SizedBox(height: 4),
        Text(label, style: const TextStyle(fontSize: 12, color: Colors.grey)),
      ]),
    );
  }
}
