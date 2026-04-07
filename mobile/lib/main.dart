import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'config/env_config.dart';
import 'services/api_service.dart';
import 'screens/home_screen.dart';
import 'screens/task_list_screen.dart';
import 'screens/plugin_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await EnvConfig.init();

  runApp(
    ChangeNotifierProvider(
      create: (_) => ApiService(),
      child: const DocReviewApp(),
    ),
  );
}

class DocReviewApp extends StatelessWidget {
  const DocReviewApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'DocReview',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: Colors.blue,
        useMaterial3: true,
        brightness: Brightness.light,
        appBarTheme: const AppBarTheme(centerTitle: true),
      ),
      home: const MainScreen(),
    );
  }
}

class MainScreen extends StatefulWidget {
  const MainScreen({super.key});

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  int _currentIndex = 0;

  final _screens = const [
    HomeScreen(),
    TaskListScreen(),
    PluginScreen(),
    _AboutScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(index: _currentIndex, children: _screens),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentIndex,
        onDestinationSelected: (i) => setState(() => _currentIndex = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.edit_document), label: '校对'),
          NavigationDestination(icon: Icon(Icons.list_alt), label: '任务'),
          NavigationDestination(icon: Icon(Icons.extension), label: '插件'),
          NavigationDestination(icon: Icon(Icons.info_outline), label: '关于'),
        ],
      ),
    );
  }
}

class _AboutScreen extends StatelessWidget {
  const _AboutScreen();

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiService>();
    return Scaffold(
      appBar: AppBar(title: const Text('关于')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const Icon(Icons.fact_check_outlined, size: 80, color: Colors.blue),
          const SizedBox(height: 16),
          Text('DocReview', style: Theme.of(context).textTheme.headlineMedium, textAlign: TextAlign.center),
          const SizedBox(height: 8),
          Text('通用文档校对智能体 v1.0.0', style: Theme.of(context).textTheme.bodyMedium, textAlign: TextAlign.center),
          const SizedBox(height: 32),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('校对能力', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                const Text('传统校对：字词纠错、语法检查、语序调整、标点规范、敏感词过滤'),
                const SizedBox(height: 4),
                const Text('AI 校对：知识错误识别、固定搭配纠正、政治差错检测、意识形态风险提示'),
              ]),
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: ListTile(
              title: const Text('API 地址'),
              subtitle: Text(api.baseUrl),
              trailing: IconButton(
                icon: const Icon(Icons.edit),
                onPressed: () => _showApiUrlDialog(context, api),
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _showApiUrlDialog(BuildContext context, ApiService api) {
    final controller = TextEditingController(text: api.baseUrl);
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('设置 API 地址'),
        content: TextField(controller: controller, decoration: const InputDecoration(hintText: 'http://...')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('取消')),
          FilledButton(
            onPressed: () { api.setBaseUrl(controller.text.trim()); Navigator.pop(ctx); },
            child: const Text('保存'),
          ),
        ],
      ),
    );
  }
}
