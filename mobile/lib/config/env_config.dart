import 'package:flutter_dotenv/flutter_dotenv.dart';

/// 环境配置管理类
///
/// 支持三种配置来源（优先级从高到低）：
/// 1. 编译时环境变量：flutter run --dart-define=API_BASE_URL=http://xxx
/// 2. .env 文件：根据 --dart-define=ENV=xxx 加载对应 .env.xxx 文件
/// 3. 默认 .env 文件中的值
///
/// 使用示例：
///   开发环境：flutter run --dart-define=ENV=development
///   生产环境：flutter run --release --dart-define=ENV=production
///   自定义地址：flutter run --dart-define=API_BASE_URL=http://192.168.1.100:8000/api/v1
class EnvConfig {
  EnvConfig._();

  /// 当前运行环境名称（通过 --dart-define=ENV=xxx 传入）
  static const String env = String.fromEnvironment('ENV', defaultValue: '');

  /// 编译时传入的 API 地址（通过 --dart-define=API_BASE_URL=xxx 传入）
  static const String _dartDefineApiBaseUrl =
      String.fromEnvironment('API_BASE_URL', defaultValue: '');

  /// 初始化环境配置，在 main() 中调用
  static Future<void> init() async {
    // 根据 ENV 决定加载哪个 .env 文件
    final envFile = env.isNotEmpty ? '.env.$env' : '.env';

    try {
      await dotenv.load(fileName: envFile);
    } catch (_) {
      // 如果指定的环境文件不存在，回退加载默认 .env
      try {
        await dotenv.load(fileName: '.env');
      } catch (_) {
        // .env 文件也不存在时，仅依赖 --dart-define 或使用默认值
      }
    }
  }

  /// 获取 API 基础地址
  ///
  /// 优先级：--dart-define > .env 文件 > 硬编码默认值
  static String get apiBaseUrl {
    // 1. 编译时 --dart-define 优先级最高
    if (_dartDefineApiBaseUrl.isNotEmpty) {
      return _dartDefineApiBaseUrl;
    }

    // 2. 从 .env 文件读取
    final envValue = dotenv.env['API_BASE_URL'];
    if (envValue != null && envValue.isNotEmpty) {
      return envValue;
    }

    // 3. 兜底默认值
    return 'http://10.0.2.2:8000/api/v1';
  }
}
