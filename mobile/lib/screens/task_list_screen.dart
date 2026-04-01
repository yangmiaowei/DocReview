import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';

import '../services/api_service.dart';
import '../models/models.dart';
import 'task_detail_screen.dart';

class TaskListScreen extends StatefulWidget {
  const TaskListScreen({super.key});
  @override
  State<TaskListScreen> createState() => _TaskListScreenState();
}

class _TaskListScreenState extends State<TaskListScreen> {
  List<ProofreadTask> _tasks = [];
  bool _loading = false;
  TaskStatus? _statusFilter;

  @override
  void initState() {
    super.initState();
    _fetchTasks();
  }

  Future<void> _fetchTasks() async {
    setState(() => _loading = true);
    try {
      final api = context.read<ApiService>();
      final res = await api.listTasks(status: _statusFilter);
      setState(() => _tasks = res.items);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('加载失败: $e')));
    } finally {
      setState(() => _loading = false);
    }
  }

  Color _statusColor(TaskStatus s) {
    switch (s) {
      case TaskStatus.pending: return Colors.grey;
      case TaskStatus.processing: return Colors.blue;
      case TaskStatus.completed: return Colors.green;
      case TaskStatus.confirmed: return Colors.teal;
      case TaskStatus.failed: return Colors.red;
    }
  }

  IconData _statusIcon(TaskStatus s) {
    switch (s) {
      case TaskStatus.pending: return Icons.schedule;
      case TaskStatus.processing: return Icons.sync;
      case TaskStatus.completed: return Icons.check_circle;
      case TaskStatus.confirmed: return Icons.verified;
      case TaskStatus.failed: return Icons.error;
    }
  }

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('MM-dd HH:mm');
    return Scaffold(
      appBar: AppBar(
        title: const Text('校对任务'),
        actions: [
          PopupMenuButton<TaskStatus?>(
            icon: const Icon(Icons.filter_list),
            onSelected: (v) { _statusFilter = v; _fetchTasks(); },
            itemBuilder: (_) => [
              const PopupMenuItem(value: null, child: Text('全部')),
              ...TaskStatus.values.map((s) => PopupMenuItem(value: s, child: Text(s.label))),
            ],
          ),
          IconButton(icon: const Icon(Icons.refresh), onPressed: _fetchTasks),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _fetchTasks,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _tasks.isEmpty
                ? const Center(child: Text('暂无任务', style: TextStyle(color: Colors.grey)))
                : ListView.builder(
                    itemCount: _tasks.length,
                    itemBuilder: (ctx, i) {
                      final task = _tasks[i];
                      return Card(
                        margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                        child: ListTile(
                          leading: Icon(_statusIcon(task.status), color: _statusColor(task.status)),
                          title: Text('任务 ${task.id.substring(0, 8)}...', style: const TextStyle(fontFamily: 'monospace', fontSize: 14)),
                          subtitle: Row(children: [
                            Chip(label: Text(task.status.label, style: const TextStyle(fontSize: 11)),
                              backgroundColor: _statusColor(task.status).withAlpha(30), padding: EdgeInsets.zero,
                              materialTapTargetSize: MaterialTapTargetSize.shrinkWrap),
                            const SizedBox(width: 8),
                            if (task.errorCount > 0) Text('错误${task.errorCount}', style: const TextStyle(color: Colors.red, fontSize: 12)),
                            if (task.errorCount > 0 && task.warningCount > 0) const Text(' / ', style: TextStyle(fontSize: 12)),
                            if (task.warningCount > 0) Text('警告${task.warningCount}', style: const TextStyle(color: Colors.orange, fontSize: 12)),
                          ]),
                          trailing: Text(dateFormat.format(task.createdAt.toLocal()), style: const TextStyle(fontSize: 12, color: Colors.grey)),
                          onTap: () async {
                            await Navigator.push(context, MaterialPageRoute(builder: (_) => TaskDetailScreen(taskId: task.id)));
                            _fetchTasks();
                          },
                        ),
                      );
                    },
                  ),
      ),
    );
  }
}
