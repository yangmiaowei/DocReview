import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import '../config/env_config.dart';
import '../models/models.dart';

/// API 服务 - 与后端通信的核心服务层
class ApiService extends ChangeNotifier {
  String _baseUrl = EnvConfig.apiBaseUrl;

  String get baseUrl => _baseUrl;

  void setBaseUrl(String url) {
    _baseUrl = url.endsWith('/') ? url.substring(0, url.length - 1) : url;
    notifyListeners();
  }

  final http.Client _client = http.Client();

  Map<String, dynamic> _handleResponse(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return {};
      return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    } else {
      String message;
      try {
        final body = jsonDecode(utf8.decode(response.bodyBytes));
        message = body['detail'] ?? body['message'] ?? '请求失败';
      } catch (_) {
        message = '服务器错误 (${response.statusCode})';
      }
      throw ApiException(response.statusCode, message);
    }
  }

  List<dynamic> _handleListResponse(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return [];
      return jsonDecode(utf8.decode(response.bodyBytes)) as List<dynamic>;
    } else {
      throw ApiException(response.statusCode, '请求失败');
    }
  }

  Map<String, String> get _headers => {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };

  // ==================== 文档 API ====================

  Future<Document> uploadDocument({required String filePath, required String filename}) async {
    final uri = Uri.parse('$_baseUrl/documents/upload');
    final request = http.MultipartRequest('POST', uri);
    final ext = filename.split('.').last.toLowerCase();
    final mimeTypes = {
      'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'pdf': 'application/pdf',
      'txt': 'text/plain',
      'md': 'text/markdown',
    };
    final mimeType = mimeTypes[ext] ?? 'application/octet-stream';
    final parts = mimeType.split('/');
    request.files.add(await http.MultipartFile.fromPath(
      'file', filePath, filename: filename,
      contentType: MediaType(parts[0], parts[1]),
    ));
    final streamedResponse = await _client.send(request);
    final response = await http.Response.fromStream(streamedResponse);
    return Document.fromJson(_handleResponse(response));
  }

  Future<List<Document>> listDocuments({int skip = 0, int limit = 20}) async {
    final response = await _client.get(
      Uri.parse('$_baseUrl/documents?skip=$skip&limit=$limit'), headers: _headers);
    return _handleListResponse(response)
        .map((e) => Document.fromJson(e as Map<String, dynamic>)).toList();
  }

  // ==================== 校对任务 API ====================

  Future<ProofreadTask> createTask({required String documentId, List<String>? enabledPlugins}) async {
    final body = <String, dynamic>{'document_id': documentId};
    if (enabledPlugins != null) body['enabled_plugins'] = enabledPlugins;
    final response = await _client.post(
      Uri.parse('$_baseUrl/tasks'), headers: _headers, body: jsonEncode(body));
    return ProofreadTask.fromJson(_handleResponse(response));
  }

  Future<ProofreadTask> createTextTask({required String text, List<String>? enabledPlugins}) async {
    final body = <String, dynamic>{'text': text};
    if (enabledPlugins != null) body['enabled_plugins'] = enabledPlugins;
    final response = await _client.post(
      Uri.parse('$_baseUrl/tasks/text'), headers: _headers, body: jsonEncode(body));
    return ProofreadTask.fromJson(_handleResponse(response));
  }

  Future<TaskListResponse> listTasks({TaskStatus? status, int skip = 0, int limit = 20}) async {
    final params = <String, String>{'skip': skip.toString(), 'limit': limit.toString()};
    if (status != null) params['status'] = status.value;
    final uri = Uri.parse('$_baseUrl/tasks').replace(queryParameters: params);
    final response = await _client.get(uri, headers: _headers);
    return TaskListResponse.fromJson(_handleResponse(response));
  }

  Future<ProofreadTask> getTaskDetail(String taskId) async {
    final response = await _client.get(Uri.parse('$_baseUrl/tasks/$taskId'), headers: _headers);
    return ProofreadTask.fromJson(_handleResponse(response));
  }

  Future<ProofreadTask> confirmTask(String taskId) async {
    final response = await _client.post(Uri.parse('$_baseUrl/tasks/$taskId/confirm'), headers: _headers);
    return ProofreadTask.fromJson(_handleResponse(response));
  }

  // ==================== 问题操作 API ====================

  Future<ProofreadIssue> updateIssueAction({
    required String taskId, required String issueId,
    required IssueAction action, String? comment,
  }) async {
    final body = <String, dynamic>{'action': action.value};
    if (comment != null) body['comment'] = comment;
    final response = await _client.put(
      Uri.parse('$_baseUrl/tasks/$taskId/issues/$issueId/action'),
      headers: _headers, body: jsonEncode(body));
    return ProofreadIssue.fromJson(_handleResponse(response));
  }

  // ==================== 插件 API ====================

  Future<List<PluginConfig>> listPlugins() async {
    final response = await _client.get(Uri.parse('$_baseUrl/plugins'), headers: _headers);
    return PluginListResponse.fromJson(_handleResponse(response)).plugins;
  }

  Future<PluginConfig> updatePlugin({required String pluginName, bool? enabled}) async {
    final body = <String, dynamic>{};
    if (enabled != null) body['enabled'] = enabled;
    final response = await _client.put(
      Uri.parse('$_baseUrl/plugins/$pluginName'), headers: _headers, body: jsonEncode(body));
    return PluginConfig.fromJson(_handleResponse(response));
  }

  @override
  void dispose() {
    _client.close();
    super.dispose();
  }
}

class ApiException implements Exception {
  final int statusCode;
  final String message;
  ApiException(this.statusCode, this.message);
  @override
  String toString() => 'ApiException($statusCode): $message';
}
