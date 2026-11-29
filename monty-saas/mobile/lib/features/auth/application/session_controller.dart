import 'package:flutter/foundation.dart';

import '../../../core/network/api_client.dart';
import '../data/session_repository.dart';
import '../domain/session.dart';

enum SessionStatus { initializing, unauthenticated, authenticating, authenticated }

/// Single source of truth for the authenticated session. The router listens to
/// this controller so login, registration and expiry redirect declaratively.
class SessionController extends ChangeNotifier {
  SessionController({required this.repository}) {
    repository.onSessionExpired = _handleExpired;
  }

  final SessionRepository repository;

  SessionStatus _status = SessionStatus.initializing;
  Session? _session;
  String? _error;

  SessionStatus get status => _status;
  Session? get session => _session;
  String? get error => _error;
  bool get isAuthenticated => _status == SessionStatus.authenticated;
  bool get isBusy => _status == SessionStatus.authenticating;
  bool get isInitializing => _status == SessionStatus.initializing;
  bool get isOffline => _session?.offline ?? false;

  bool can(String permission) => _session?.hasPermission(permission) ?? false;

  Future<void> restore() async {
    _status = SessionStatus.initializing;
    _error = null;
    notifyListeners();
    try {
      _session = await repository.restore();
      _status = _session == null
          ? SessionStatus.unauthenticated
          : SessionStatus.authenticated;
    } on ApiException catch (error) {
      _session = null;
      _status = SessionStatus.unauthenticated;
      _error = error.message;
    } catch (_) {
      _session = null;
      _status = SessionStatus.unauthenticated;
      _error = 'Impossible de vérifier la session enregistrée.';
    }
    notifyListeners();
  }

  /// Revalidates the current token without sending the router back to the
  /// splash screen; used by pull-to-refresh from an authenticated screen.
  Future<void> refresh() async {
    if (_status != SessionStatus.authenticated) return restore();
    try {
      final restored = await repository.restore();
      if (restored == null) {
        _session = null;
        _status = SessionStatus.unauthenticated;
        _error = 'Votre session a expiré. Reconnectez-vous.';
      } else {
        _session = restored;
        _error = null;
      }
    } on ApiException catch (error) {
      _error = error.message;
    }
    notifyListeners();
  }

  Future<bool> signIn(String email, String password) =>
      _authenticate(() => repository.signIn(email, password));

  Future<bool> registerAgency({
    required String agencyName,
    required String email,
    required String password,
    required String displayName,
    String city = 'Lyon',
    String countryCode = 'FR',
  }) =>
      _authenticate(() => repository.registerAgency(
            agencyName: agencyName,
            email: email,
            password: password,
            displayName: displayName,
            city: city,
            countryCode: countryCode,
          ));

  Future<bool> registerClient({
    required String email,
    required String password,
    required String displayName,
    String role = 'BUYER',
    String countryCode = 'FR',
  }) =>
      _authenticate(() => repository.registerClient(
            email: email,
            password: password,
            displayName: displayName,
            role: role,
            countryCode: countryCode,
          ));

  Future<bool> _authenticate(Future<Session> Function() action) async {
    if (_status == SessionStatus.authenticating) return false;
    _status = SessionStatus.authenticating;
    _error = null;
    notifyListeners();
    try {
      _session = await action();
      _status = SessionStatus.authenticated;
      notifyListeners();
      return true;
    } on ApiException catch (error) {
      _error = error.message;
    } catch (_) {
      _error = 'Opération impossible. Réessayez.';
    }
    _status = SessionStatus.unauthenticated;
    notifyListeners();
    return false;
  }

  Future<void> signOut() async {
    _session = null;
    _error = null;
    _status = SessionStatus.unauthenticated;
    notifyListeners();
    await repository.signOut();
  }

  void clearError() {
    if (_error == null) return;
    _error = null;
    notifyListeners();
  }

  void showError(String message) {
    _error = message;
    notifyListeners();
  }

  void _handleExpired() {
    _session = null;
    _status = SessionStatus.unauthenticated;
    _error = 'Votre session a expiré. Reconnectez-vous.';
    notifyListeners();
  }

  @override
  void dispose() {
    repository.onSessionExpired = null;
    super.dispose();
  }
}
