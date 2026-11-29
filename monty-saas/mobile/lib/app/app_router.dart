import 'package:flutter/material.dart';

import '../features/auth/application/session_controller.dart';
import '../features/auth/presentation/login_screen.dart';
import '../features/auth/presentation/register_screen.dart';
import '../features/crm/data/crm_repository.dart';
import '../features/crm/presentation/contact_detail_screen.dart';
import '../features/crm/presentation/crm_screen.dart';
import '../features/home/presentation/home_screen.dart';
import 'app_routes.dart';
import 'splash_screen.dart';

@immutable
class AppRouteConfiguration {
  const AppRouteConfiguration(this.location);

  final String location;

  @override
  bool operator ==(Object other) =>
      other is AppRouteConfiguration && other.location == location;

  @override
  int get hashCode => location.hashCode;
}

class AppRouteParser extends RouteInformationParser<AppRouteConfiguration> {
  @override
  Future<AppRouteConfiguration> parseRouteInformation(
    RouteInformation routeInformation,
  ) async {
    final uri = routeInformation.uri;
    return AppRouteConfiguration(
      AppRoutes.normalize(uri.path, uri.queryParameters),
    );
  }

  @override
  RouteInformation restoreRouteInformation(
    AppRouteConfiguration configuration,
  ) =>
      RouteInformation(uri: Uri.parse(configuration.location));
}

/// Declarative router with an authentication guard.
///
/// The URL is the source of truth: `/crm` and `/crm/contact/<id>` are directly
/// linkable on web, and an unauthenticated visitor is redirected to `/login`.
class AppRouterDelegate extends RouterDelegate<AppRouteConfiguration>
    with ChangeNotifier, PopNavigatorRouterDelegateMixin<AppRouteConfiguration> {
  AppRouterDelegate({
    required this.session,
    required this.apiConfigured,
  }) {
    _status = session.status;
    session.addListener(_onSessionChanged);
  }

  final SessionController session;
  final bool apiConfigured;

  @override
  final GlobalKey<NavigatorState> navigatorKey =
      GlobalKey<NavigatorState>(debugLabel: 'app-navigator');

  List<String> _stack = <String>[AppRoutes.home];
  String? _pendingLocation;
  late SessionStatus _status;
  bool _disposed = false;

  @override
  AppRouteConfiguration get currentConfiguration =>
      AppRouteConfiguration(_visibleLocation);

  String get _visibleLocation {
    if (session.isInitializing) return AppRoutes.splash;
    if (!session.isAuthenticated) {
      return _stack.contains(AppRoutes.register)
          ? AppRoutes.register
          : AppRoutes.login;
    }
    return _stack.isEmpty ? AppRoutes.home : _stack.last;
  }

  @override
  Future<void> setNewRoutePath(AppRouteConfiguration configuration) async {
    final location = configuration.location;
    // Remember a deep link opened before the session finishes restoring so the
    // authenticated redirect can honour it instead of falling back to /home.
    _pendingLocation = location == AppRoutes.login ||
            location == AppRoutes.register ||
            location == AppRoutes.splash
        ? null
        : location;
    _stack = session.isAuthenticated
        ? _authenticatedStackFor(location)
        : _anonymousStackFor(location);
    notifyListeners();
  }

  List<String> _authenticatedStackFor(String location) {
    if (location == AppRoutes.crm) {
      return <String>[AppRoutes.home, AppRoutes.crm];
    }
    if (AppRoutes.contactId(location) != null) {
      return <String>[AppRoutes.home, AppRoutes.crm, location];
    }
    return <String>[AppRoutes.home];
  }

  List<String> _anonymousStackFor(String location) {
    if (location == AppRoutes.register) {
      return <String>[AppRoutes.login, AppRoutes.register];
    }
    return <String>[AppRoutes.login];
  }

  void open(String location) {
    if (session.isAuthenticated) {
      _stack = _authenticatedStackFor(location);
    } else {
      _stack = _anonymousStackFor(location);
    }
    notifyListeners();
  }

  void openCrm() => open(AppRoutes.crm);

  void openContact(String contactId) => open(AppRoutes.contact(contactId));

  void openRegister() => open(AppRoutes.register);

  void openLogin() => open(AppRoutes.login);

  Future<void> refreshSession() => session.refresh();

  @override
  Future<bool> popRoute() async {
    if (_stack.length > 1) {
      _stack = List<String>.of(_stack)..removeLast();
      notifyListeners();
      return true;
    }
    return false;
  }

  void _onSessionChanged() {
    final status = session.status;
    if (status != _status) {
      if (status == SessionStatus.authenticated &&
          _status != SessionStatus.authenticated) {
        _stack = _authenticatedStackFor(_pendingLocation ?? AppRoutes.home);
        _pendingLocation = null;
      } else if (status == SessionStatus.unauthenticated &&
          _status == SessionStatus.authenticated) {
        _stack = <String>[AppRoutes.login];
      }
      _status = status;
    }
    if (!_disposed) notifyListeners();
  }

  @override
  Widget build(BuildContext context) {
    final pages = _buildPages();
    return Navigator(
      key: navigatorKey,
      pages: pages,
      onDidRemovePage: _onDidRemovePage,
    );
  }

  List<Page<void>> _buildPages() {
    if (session.isInitializing) {
      return <Page<void>>[
        _page(AppRoutes.splash, const SplashScreen()),
      ];
    }
    if (!session.isAuthenticated) {
      final pages = <Page<void>>[
        _page(
          AppRoutes.login,
          LoginScreen(
            session: session,
            apiConfigured: apiConfigured,
            onRegister: openRegister,
          ),
        ),
      ];
      if (_visibleLocation == AppRoutes.register) {
        pages.add(
          _page(
            AppRoutes.register,
            RegisterScreen(session: session, onLogin: openLogin),
          ),
        );
      }
      return pages;
    }

    final stack = _sanitizedAuthenticatedStack();
    return stack.map((location) {
      if (location == AppRoutes.crm) {
        return _page(location, _buildCrm());
      }
      final contactId = AppRoutes.contactId(location);
      if (contactId != null) {
        return _page(
          location,
          ContactDetailScreen(
            session: session,
            repository: CrmRepository(session.repository.api),
            contactId: contactId,
          ),
        );
      }
      return _page(
        location,
        HomeScreen(
          session: session,
          onOpenCrm: openCrm,
          onSignOut: session.signOut,
          onRefreshSession: refreshSession,
        ),
      );
    }).toList(growable: false);
  }

  List<String> _sanitizedAuthenticatedStack() {
    if (_stack.isEmpty || _stack.first != AppRoutes.home) {
      return <String>[AppRoutes.home];
    }
    final stack = _stack
        .where((location) =>
            location != AppRoutes.login &&
            location != AppRoutes.register &&
            location != AppRoutes.splash)
        .toList();
    if (stack.isEmpty || stack.first != AppRoutes.home) {
      return <String>[AppRoutes.home];
    }
    // A contact page always needs the CRM list underneath it.
    if (stack.length == 2 && AppRoutes.contactId(stack.last) != null) {
      return <String>[AppRoutes.home, AppRoutes.crm, stack.last];
    }
    return stack;
  }

  Widget _buildCrm() => CrmScreen(
        session: session,
        onOpenContact: openContact,
      );

  Page<void> _page(String location, Widget child) => MaterialPage<void>(
        key: ValueKey<String>(location),
        name: location,
        child: child,
      );

  void _onDidRemovePage(Page<void> page) {
    final key = page.key;
    if (key is! ValueKey<String>) return;
    final location = key.value;
    final index = _stack.lastIndexOf(location);
    if (index <= 0) return;
    _stack = List<String>.of(_stack)..removeAt(index);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_disposed) notifyListeners();
    });
  }

  @override
  void dispose() {
    _disposed = true;
    session.removeListener(_onSessionChanged);
    super.dispose();
  }
}
