import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Persistence boundary for the bearer token and the non-sensitive profile.
/// Abstracting it keeps session tests free of platform channels.
abstract interface class SessionStore {
  Future<String?> readToken();
  Future<void> writeToken(String token);
  Future<void> deleteToken();
  Future<Map<String, dynamic>?> readProfile();
  Future<void> writeProfile(Map<String, dynamic> profile);
  Future<void> deleteProfile();
}

class SecureSessionStore implements SessionStore {
  SecureSessionStore({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const _tokenKey = 'mon_agent_access_token';
  static const _profileKey = 'mon_agent_session_profile';

  final FlutterSecureStorage _storage;

  // Secure storage is unavailable on some web hosts (non-secure context) and
  // in unit tests. Falling back to memory keeps the app usable for the
  // current run without ever writing credentials in the clear.
  String? _memoryToken;
  String? _memoryProfile;
  bool _memoryOnly = false;

  Future<T> _guard<T>(Future<T> Function() action, T Function() fallback) async {
    if (_memoryOnly) return fallback();
    try {
      return await action();
    } on PlatformException {
      _memoryOnly = true;
      return fallback();
    } on MissingPluginException {
      _memoryOnly = true;
      return fallback();
    } catch (_) {
      // WebCrypto can also reject non-secure origins with platform-specific
      // errors; keep the session usable in memory for the current run.
      _memoryOnly = true;
      return fallback();
    }
  }

  @override
  Future<String?> readToken() =>
      _guard(() => _storage.read(key: _tokenKey), () => _memoryToken);

  @override
  Future<void> writeToken(String token) async {
    _memoryToken = token;
    await _guard(() => _storage.write(key: _tokenKey, value: token), () {});
  }

  @override
  Future<void> deleteToken() async {
    _memoryToken = null;
    await _guard(() => _storage.delete(key: _tokenKey), () {});
  }

  @override
  Future<Map<String, dynamic>?> readProfile() => _guard(() async {
        final raw = await _storage.read(key: _profileKey);
        if (raw == null || raw.isEmpty) return null;
        final decoded = jsonDecode(raw);
        return decoded is Map<String, dynamic> ? decoded : null;
      }, () {
        final raw = _memoryProfile;
        if (raw == null) return null;
        final decoded = jsonDecode(raw);
        return decoded is Map<String, dynamic> ? decoded : null;
      });

  @override
  Future<void> writeProfile(Map<String, dynamic> profile) async {
    final raw = jsonEncode(profile);
    _memoryProfile = raw;
    await _guard(() => _storage.write(key: _profileKey, value: raw), () {});
  }

  @override
  Future<void> deleteProfile() async {
    _memoryProfile = null;
    await _guard(() => _storage.delete(key: _profileKey), () {});
  }
}

class MemorySessionStore implements SessionStore {
  MemorySessionStore({String? token, Map<String, dynamic>? profile})
      : _token = token,
        _profile = profile;

  String? _token;
  Map<String, dynamic>? _profile;

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<void> writeToken(String token) async => _token = token;

  @override
  Future<void> deleteToken() async => _token = null;

  @override
  Future<Map<String, dynamic>?> readProfile() async =>
      _profile == null ? null : Map<String, dynamic>.from(_profile!);

  @override
  Future<void> writeProfile(Map<String, dynamic> profile) async =>
      _profile = Map<String, dynamic>.from(profile);

  @override
  Future<void> deleteProfile() async => _profile = null;
}
