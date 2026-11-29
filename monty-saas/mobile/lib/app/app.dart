import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import '../core/config/app_config.dart';
import '../core/network/api_client.dart';
import '../features/auth/application/session_controller.dart';
import '../features/auth/data/session_repository.dart';
import 'app_router.dart';
import 'theme.dart';

class MonAgentApp extends StatefulWidget {
  const MonAgentApp({
    this.sessionController,
    this.apiConfigured,
    super.key,
  });

  /// Injectable for widget tests and integration flows.
  final SessionController? sessionController;
  final bool? apiConfigured;

  @override
  State<MonAgentApp> createState() => _MonAgentAppState();
}

class _MonAgentAppState extends State<MonAgentApp> {
  late final bool _ownsSession = widget.sessionController == null;
  late final ApiClient _apiClient;
  late final SessionController _session;
  late final AppRouterDelegate _router;

  @override
  void initState() {
    super.initState();
    if (_ownsSession) {
      _apiClient = ApiClient(baseUrl: AppConfig.effectiveApiBaseUrl);
      _session = SessionController(
        repository: SessionRepository(api: _apiClient),
      );
      _session.restore();
    } else {
      _session = widget.sessionController!;
      _apiClient = _session.repository.api;
    }
    _router = AppRouterDelegate(
      session: _session,
      apiConfigured: widget.apiConfigured ?? AppConfig.isApiConfigured,
    );
  }

  @override
  void dispose() {
    _router.dispose();
    if (_ownsSession) {
      _session.dispose();
      _apiClient.close();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp.router(
        title: 'MON-AGENT',
        debugShowCheckedModeBanner: false,
        theme: buildAppTheme(),
        routerDelegate: _router,
        routeInformationParser: AppRouteParser(),
        backButtonDispatcher: RootBackButtonDispatcher(),
        locale: const Locale('fr'),
        supportedLocales: const <Locale>[Locale('fr'), Locale('en')],
        localizationsDelegates: const <LocalizationsDelegate<dynamic>>[
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        builder: (context, child) => MediaQuery.withClampedTextScaling(
          minScaleFactor: 0.8,
          maxScaleFactor: 2.0,
          child: child ?? const SizedBox.shrink(),
        ),
      );
}
