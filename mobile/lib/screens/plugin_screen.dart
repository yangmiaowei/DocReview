import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_service.dart';
import '../models/models.dart';

class PluginScreen extends StatefulWidget {
  const PluginScreen({super.key});
  @override
  State<PluginScreen> createState() => _PluginScreenState();
}

class _PluginScreenState extends State<PluginScreen> {
  List<PluginConfig> _plugins = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _fetchPlugins();
  }

  Future<void> _fetchPlugins() async {
    setState(() => _loading = true);
    try {
      final api = context.read<ApiService>();
      final plugins = await api.listPlugins();
      setState(() => _plugins = plugins);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('加载失败: $e')));
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _togglePlugin(PluginConfig plugin) async {
    try {
      final api = context.read<ApiService>();
      await api.updatePlugin(pluginName: plugin.pluginName, enabled: !plugin.enabled);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('${plugin.displayName} 已${plugin.enabled ? "禁用" : "启用"}')));
      }
      _fetchPlugins();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('操作失败: $e')));
    }
  }

  bool _isAIPlugin(String name) =>
      ['knowledge', 'collocation', 'political', 'ideology'].contains(name);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('插件管理'),
        actions: [IconButton(icon: const Icon(Icons.refresh), onPressed: _fetchPlugins)],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _fetchPlugins,
              child: ListView.builder(
                padding: const EdgeInsets.all(8),
                itemCount: _plugins.length,
                itemBuilder: (ctx, i) {
                  final plugin = _plugins[i];
                  final isAI = _isAIPlugin(plugin.pluginName);
                  return Card(
                    child: ListTile(
                      leading: CircleAvatar(
                        backgroundColor: isAI ? Colors.purple.shade50 : Colors.blue.shade50,
                        child: Icon(isAI ? Icons.smart_toy : Icons.build,
                            color: isAI ? Colors.purple : Colors.blue, size: 20),
                      ),
                      title: Row(children: [
                        Text(plugin.displayName, style: const TextStyle(fontWeight: FontWeight.w500)),
                        const SizedBox(width: 8),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: isAI ? Colors.purple.shade50 : Colors.blue.shade50,
                            borderRadius: BorderRadius.circular(4)),
                          child: Text(isAI ? 'AI' : '规则', style: TextStyle(
                            fontSize: 10, color: isAI ? Colors.purple : Colors.blue)),
                        ),
                      ]),
                      subtitle: plugin.description != null
                          ? Text(plugin.description!, maxLines: 2, overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 12))
                          : null,
                      trailing: Switch(
                        value: plugin.enabled,
                        onChanged: (_) => _togglePlugin(plugin),
                      ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
