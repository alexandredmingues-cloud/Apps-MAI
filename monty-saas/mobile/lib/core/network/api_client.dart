import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

/// Categories used by the UI to decide between retry, re-authentication and
/// plain error messages.
enum ApiErrorKind {
  network,
  timeout,
  unauthorized,
  forbidden,
  notFound,
  validation,
  server,
  decoding,
  unexpected,
}

class ApiException implements Exception {
  const ApiException(
    this.message, {
    this.statusCode,
    this.kind = ApiErrorKind.unexpected,
    this.detail,
  });

  final String message;
  final int? statusCode;
  final ApiErrorKind kind;
  final String? detail;

  bool get isRetryable =>
      kind == ApiErrorKind.network ||
      kind == ApiErrorKind.timeout ||
      kind == ApiErrorKind.server;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({
    required String baseUrl,
    http.Client? client,
    this.timeout = const Duration(seconds: 20),
    this.retries = 1,
  })  : _baseUri = Uri.parse(baseUrl.trim().replaceAll(RegExp(r'/+$'), '')),
        _client = client ?? http.Client();

  final Uri _baseUri;
  final http.Client _client;
  final Duration timeout;

  /// Number of extra attempts for idempotent GET requests on transient
  /// network failures. POST requests are never retried automatically.
  final int retries;

  String? accessToken;

  /// Invoked once when an authenticated request receives HTTP 401 so the
  /// session layer can invalidate the stored token.
  void Function()? onUnauthorized;

  Uri get baseUri => _baseUri;

  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) =>
      _request(
        'POST',
        '/api/v1/auth/login',
        body: <String, Object>{'email': email.trim(), 'password': password},
      );

  Future<Map<String, dynamic>> registerAgency({
    required String agencyName,
    required String email,
    required String password,
    required String displayName,
    String city = 'Lyon',
    String countryCode = 'FR',
  }) =>
      _request('POST', '/api/v1/auth/register', body: <String, Object>{
        'agency_name': agencyName.trim(),
        'email': email.trim(),
        'password': password,
        'display_name': displayName.trim(),
        'city': city.trim(),
        'country_code': countryCode,
      });

  Future<Map<String, dynamic>> registerClient({
    required String email,
    required String password,
    required String displayName,
    String role = 'BUYER',
    String countryCode = 'FR',
  }) =>
      _request('POST', '/api/v1/auth/register-client', body: <String, Object>{
        'email': email.trim(),
        'password': password,
        'display_name': displayName.trim(),
        'role': role,
        'country_code': countryCode,
      });

  Future<Map<String, dynamic>> currentUser() =>
      _request('GET', '/api/v1/auth/me', authenticated: true);

  Future<Map<String, dynamic>> getJson(
    String path, {
    Map<String, String>? query,
  }) =>
      _request('GET', path, authenticated: true, query: query);

  Future<Map<String, dynamic>> postJson(
    String path, {
    Map<String, Object?>? body,
  }) =>
      _request('POST', path, body: body, authenticated: true);

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, Object?>? body,
    bool authenticated = false,
    Map<String, String>? query,
  }) async {
    final attempts = method == 'GET' ? retries + 1 : 1;
    ApiException? lastError;

    for (var attempt = 0; attempt < attempts; attempt++) {
      try {
        return await _send(
          method,
          path,
          body: body,
          authenticated: authenticated,
          query: query,
        );
      } on ApiException catch (error) {
        lastError = error;
        if (!error.isRetryable || attempt + 1 >= attempts) rethrow;
      }
    }
    throw lastError!;
  }

  Future<Map<String, dynamic>> _send(
    String method,
    String path, {
    Map<String, Object?>? body,
    required bool authenticated,
    Map<String, String>? query,
  }) async {
    final headers = <String, String>{'Accept': 'application/json'};
    if (body != null) headers['Content-Type'] = 'application/json';
    if (authenticated && (accessToken?.isNotEmpty ?? false)) {
      headers['Authorization'] = 'Bearer $accessToken';
    }

    late http.Response response;
    try {
      final resolved = _baseUri.resolve(path);
      final uri = query == null || query.isEmpty
          ? resolved
          : resolved.replace(queryParameters: query);
      final future = method == 'POST'
          ? _client.post(
              uri,
              headers: headers,
              body: body == null ? null : jsonEncode(body),
            )
          : _client.get(uri, headers: headers);
      response = await future.timeout(timeout);
    } on TimeoutException {
      throw const ApiException(
        'Le serveur met trop de temps à répondre. Vérifiez votre connexion.',
        kind: ApiErrorKind.timeout,
      );
    } on SocketException {
      throw const ApiException(
        'Serveur inaccessible. Vérifiez votre connexion réseau.',
        kind: ApiErrorKind.network,
      );
    } on http.ClientException {
      throw const ApiException(
        'Connexion interrompue. Réessayez.',
        kind: ApiErrorKind.network,
      );
    } on Exception {
      throw const ApiException(
        'Serveur inaccessible. Vérifiez votre connexion.',
        kind: ApiErrorKind.network,
      );
    }

    dynamic decoded;
    var decodingFailed = false;
    if (response.body.isNotEmpty) {
      try {
        decoded = jsonDecode(response.body);
      } on FormatException {
        decodingFailed = true;
      }
    } else {
      decoded = <String, dynamic>{};
    }

    final status = response.statusCode;
    if (status < 200 || status >= 300) {
      if (status == 401 && authenticated) onUnauthorized?.call();
      throw _httpError(status, decoded);
    }
    if (decodingFailed) {
      throw ApiException(
        'Réponse serveur illisible.',
        statusCode: status,
        kind: ApiErrorKind.decoding,
      );
    }
    if (decoded is! Map<String, dynamic>) {
      throw ApiException(
        'Format de réponse serveur inattendu.',
        statusCode: status,
        kind: ApiErrorKind.decoding,
      );
    }
    return decoded;
  }

  ApiException _httpError(int status, dynamic decoded) {
    final detail = _extractDetail(decoded);
    final kind = switch (status) {
      401 => ApiErrorKind.unauthorized,
      403 => ApiErrorKind.forbidden,
      404 => ApiErrorKind.notFound,
      422 => ApiErrorKind.validation,
      >= 500 => ApiErrorKind.server,
      _ => ApiErrorKind.unexpected,
    };
    final fallback = switch (kind) {
      ApiErrorKind.unauthorized => 'Session expirée. Reconnectez-vous.',
      ApiErrorKind.forbidden => 'Accès refusé pour ce compte.',
      ApiErrorKind.notFound => 'Ressource introuvable.',
      ApiErrorKind.validation => 'Données invalides. Vérifiez le formulaire.',
      ApiErrorKind.server => 'Erreur serveur. Réessayez plus tard.',
      _ => 'Erreur serveur.',
    };
    return ApiException(
      detail ?? fallback,
      statusCode: status,
      kind: kind,
      detail: detail,
    );
  }

  String? _extractDetail(dynamic decoded) {
    if (decoded is! Map) return null;
    final detail = decoded['detail'];
    if (detail is String && detail.trim().isNotEmpty) return detail;
    if (detail is List) {
      final messages = detail
          .whereType<Map>()
          .map((entry) => entry['msg'])
          .whereType<String>()
          .where((message) => message.trim().isNotEmpty)
          .toList();
      if (messages.isNotEmpty) return messages.join(' • ');
    }
    return null;
  }

  void close() => _client.close();
}
