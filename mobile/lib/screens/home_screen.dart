import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:file_picker/file_picker.dart';

import '../services/api_service.dart';
import '../models/models.dart';
import 'task_detail_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  final _textController = TextEditingController();
  bool _loading = false;
  String _statusMessage = '';

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    _textController.dispose();
    super.dispose();
  }

  Future<void> _pickAndUpload() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['docx', 'pdf', 'txt', 'md'],
    );
    if (result == null || result.files.isEmpty) return;
    final file = result.files.first;
    if (file.path == null) return;

    setState(() { _loading = true; _statusMessage = '上传文档中...'; });
    try {
      final api = context.read<ApiService>();
      final doc = await api.uploadDocument(filePath: file.path!, filename: file.name);
      setState(() => _statusMessage = '创建校对任务...');
      final task = await api.createTask(documentId: doc.id);
      setState(() { _loading = false; _statusMessage = ''; });
      if (mounted) {
        Navigator.push(context, MaterialPageRoute(
          builder: (_) => TaskDetailScreen(taskId: task.id)));
      }
    } on ApiException catch (e) {
      setState(() { _loading = false; _statusMessage = ''; });
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    } catch (e) {
      setState(() { _loading = false; _statusMessage = ''; });
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('操作失败: $e')));
    }
  }

  Future<void> _submitText() async {
    final text = _textController.text.trim();
    if (text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('请输入待校对文本')));
      return;
    }
    setState(() { _loading = true; _statusMessage = '创建校对任务...'; });
    try {
      final api = context.read<ApiService>();
      final task = await api.createTextTask(text: text);
      setState(() { _loading = false; _statusMessage = ''; });
      if (mounted) {
        Navigator.push(context, MaterialPageRoute(
          builder: (_) => TaskDetailScreen(taskId: task.id)));
      }
    } on ApiException catch (e) {
      setState(() { _loading = false; _statusMessage = ''; });
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    } catch (e) {
      setState(() { _loading = false; _statusMessage = ''; });
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('操作失败: $e')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('文档校对'),
        bottom: TabBar(controller: _tabController, tabs: const [
          Tab(icon: Icon(Icons.upload_file), text: '上传文档'),
          Tab(icon: Icon(Icons.edit_note), text: '在线输入'),
        ]),
      ),
      body: Stack(children: [
        TabBarView(controller: _tabController, children: [
          // 上传文档
          Center(
            child: Padding(
              padding: const EdgeInsets.all(32),
              child: Column(mainAxisSize: MainAxisSize.min, children: [
                Icon(Icons.cloud_upload_outlined, size: 80, color: Theme.of(context).colorScheme.primary),
                const SizedBox(height: 16),
                const Text('支持 .docx、.pdf、.txt、.md 格式', style: TextStyle(color: Colors.grey)),
                const SizedBox(height: 24),
                FilledButton.icon(
                  onPressed: _loading ? null : _pickAndUpload,
                  icon: const Icon(Icons.folder_open),
                  label: const Text('选择文件'),
                ),
              ]),
            ),
          ),
          // 在线输入
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(children: [
              Expanded(
                child: TextField(
                  controller: _textController,
                  maxLines: null,
                  expands: true,
                  textAlignVertical: TextAlignVertical.top,
                  decoration: const InputDecoration(
                    hintText: '请输入或粘贴待校对的文本内容...',
                    border: OutlineInputBorder(),
                    alignLabelWithHint: true,
                  ),
                ),
              ),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: _loading ? null : _submitText,
                  icon: const Icon(Icons.rocket_launch),
                  label: const Text('开始校对'),
                ),
              ),
            ]),
          ),
        ]),
        if (_loading)
          Container(
            color: Colors.black26,
            child: Center(
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(32),
                  child: Column(mainAxisSize: MainAxisSize.min, children: [
                    const CircularProgressIndicator(),
                    const SizedBox(height: 16),
                    Text(_statusMessage),
                  ]),
                ),
              ),
            ),
          ),
      ]),
    );
  }
}
