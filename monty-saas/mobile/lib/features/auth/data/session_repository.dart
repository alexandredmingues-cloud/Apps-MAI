import 'dart:async';

import '../../../core/network/api_client.dart';
import '../domain/session.dart';
import 'session_store.dart';

class SessionRepository {
  SessionRepository({required this.api, SessionStore? store})
      : _store = store ?? SecureSessionStore() {
    api.onUnauthorized = _onUnauthorized;
  }

  final ApiClient api;
  final SessionStore _store;

  /// Called when the backend rejects the stored token, so the presentation
  /// layer can surface a "session expirée" message.
  void Function()? onSessionExpired;

  Session? _lastSession;
  Session? get lastSession => _lastSession;

  Future<Session> signIn(String email, String password) async {
    final response = await api.login(email: email, password: password);
    return _establish(response);
  }

  Future<Session> registerAgency({
    required String agencyName,
    required String email,
    required String password,
    required String displayName,
    String city = 'Lyon',
    String countryCode = 'FR',
  }) async {
    final response = await api.registerAgency(
      agencyName: agencyName,
      email: email,
      password: password,
      displayName: displayName,
      city: city,
      countryCode: countryCode,
    );
    return _establish(response);
  }

  Future<Session> registerClient({
    required String email,
    required String password,
    required String displayName,
    String role = 'BUYER',
    String countryCode = 'FR',
  }) async {
    final response = await api.registerClient(
      email: email,
      password: password,
      displayName: displayName,
      role: role,
      countryCode: countryCode,
    );
    return _establish(response);
  }

  /// Validates the persisted token with `/auth/me` and merges the result with
  /// the locally stored profile. When the backend is unreachable, the stored
  /// profile is returned in offline mode instead of dropping the session.
  Future<Session?> restore() async {
    final token = await _store.readToken();
    if (token == null || token.isEmpty) return null;

    final expiry = parseJwtExpiry(token);
    if (expiry != null && DateTime.now().toUtc().isAfter(expiry)) {
      await signOut();
      return null;
    }

    final stored = await _store.readProfile();
    api.accessToken = token;
    try {
      final me = await api.currentUser();
      final merged = <String, dynamic>{
        ...?stored,
        ...me,
        'access_token': token,
        'offline': false,
      };
      final session = Session.fromJson(merged);
      await _persist(session);
      return session;
    } on ApiException catch (error) {
      if (error.statusCode == 401 || error.statusCode == 403) {
        await signOut();
        return null;
      }
      // A backend outage must not erase a valid local session. Only an
      // explicit auth rejection invalidates the stored token.
      final transient = error.kind == ApiErrorKind.network ||
          error.kind == ApiErrorKind.timeout ||
          error.kind == ApiErrorKind.server ||
          error.kind == ApiErrorKind.unexpected;
      if (stored != null && transient) {
        final offline = Session.fromJson(<String, dynamic>{
          ...stored,
          'access_token': token,
          'offline': true,
        });
        _lastSession = offline;
        return offline;
      }
      rethrow;
    }
  }

  Future<Session?> refresh() => restore();

  Future<void> signOut() async {
    _lastSession = null;
    api.accessToken = null;
    await _store.deleteToken();
    await _store.deleteProfile();
  }

  Future<Session> _establish(Map<String, dynamic> response) async {
    final token = response['access_token'];
    if (token is! String || token.isEmpty) {
      throw const ApiException(
        'Le serveur n’a pas fourni de jeton de session.',
        kind: ApiErrorKind.decoding,
      );
    }
    final session = Session.fromJson(response);
    await _persist(session);
    return session;
  }

  Future<void> _persist(Session session) async {
    api.accessToken = session.accessToken;
    _lastSession = session;
    await _store.writeToken(session.accessToken);
    await _store.writeProfile(session.toProfileJson());
  }

  void _onUnauthorized() {
    unawaited(signOut());
    onSessionExpired?.call();
  }
}
