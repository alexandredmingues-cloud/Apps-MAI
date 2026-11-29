import 'package:flutter_test/flutter_test.dart';

import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/app/theme.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/data/session_repository.dart';
import 'package:mon_agent_mobile/features/auth/data/session_store.dart';
import 'package:mon_agent_mobile/features/auth/domain/session.dart';

const agencyPermissions = <String>[
  'crm:read',
  'crm:write',
  'crm:delete_rgpd',
  'private_notes:read',
  'private_notes:write',
  'property:read',
  'property:write',
];

const agentPermissions = <String>[
  'crm:read',
  'crm:write',
  'private_notes:read',
  'private_notes:write',
  'property:read',
];

const buyerPermissions = <String>[
  'portal:buyer_self',
  'finance:simulate',
];

/// Builds a syntactically valid JWT whose `exp` claim matches [expiresAt].
/// Signature verification never happens client-side; the server does it.
String fakeJwt({DateTime? expiresAt}) {
  String encode(Map<String, Object?> value) =>
      base64Url.encode(utf8.encode(jsonEncode(value))).replaceAll('=', '');
  final header = encode(<String, Object?>{'alg': 'none', 'typ': 'JWT'});
  final payload = encode(<String, Object?>{
    'sub': 'user-test',
    if (expiresAt != null)
      'exp': expiresAt.toUtc().millisecondsSinceEpoch ~/ 1000,
  });
  return '$header.$payload.signature';
}

Map<String, dynamic> sessionPayload({
  String displayName = 'Alex Agent',
  String email = 'alex@example.test',
  String role = 'AGENT',
  List<String> permissions = agentPermissions,
  String agencyName = 'Agence Test',
  String? token,
}) {
  final accessToken = token ??
      fakeJwt(expiresAt: DateTime.now().toUtc().add(const Duration(hours: 2)));
  return <String, dynamic>{
    'access_token': accessToken,
    'token_type': 'bearer',
    'user_id': 'user-test',
    'agency_id': 'agency-test',
    'agency_name': agencyName,
    'display_name': displayName,
    'email': email,
    'role': role,
    'permissions': permissions,
  };
}

Session sessionFromPayload(Map<String, dynamic> payload) =>
    Session.fromJson(payload);

SessionRepository memoryRepository(
  http.Client client, {
  MemorySessionStore? store,
}) =>
    SessionRepository(
      api: ApiClient(
        baseUrl: 'https://api.example.test',
        client: client,
        retries: 0,
      ),
      store: store ?? MemorySessionStore(),
    );

/// Signs in through the real controller/repository stack against a mock API.
Future<SessionController> signedInController({
  String role = 'AGENT',
  List<String> permissions = agentPermissions,
  String displayName = 'Alex Agent',
  String email = 'alex@example.test',
  String agencyName = 'Agence Test',
}) async {
  final payload = sessionPayload(
    role: role,
    permissions: permissions,
    displayName: displayName,
    email: email,
    agencyName: agencyName,
  );
  final client = MockClient((request) async {
    if (request.url.path == '/api/v1/auth/login') {
      return http.Response(jsonEncode(payload), 200);
    }
    return http.Response('{"detail":"unhandled"}', 404);
  });
  final controller = SessionController(repository: memoryRepository(client));
  final ok = await controller.signIn(email, 'password-123');
  if (!ok) {
    throw StateError('Test login failed: ${controller.error}');
  }
  return controller;
}

Widget wrapApp(
  Widget child, {
  ThemeData? theme,
  TextScaler? textScaler,
}) =>
    MaterialApp(
      theme: theme ?? buildAppTheme(),
      locale: const Locale('fr'),
      supportedLocales: const <Locale>[Locale('fr')],
      localizationsDelegates: const <LocalizationsDelegate<dynamic>>[
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (context, app) {
        final data = MediaQuery.of(context);
        return MediaQuery(
          data: data.copyWith(textScaler: textScaler ?? data.textScaler),
          child: app ?? const SizedBox.shrink(),
        );
      },
      home: child,
    );

http.Response jsonResponse(Object body, [int status = 200]) =>
    http.Response(jsonEncode(body), status,
        headers: <String, String>{'content-type': 'application/json'});

void setTallScreen(WidgetTester tester) {
  tester.view.physicalSize = const Size(800, 2000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

void setWideScreen(WidgetTester tester) {
  tester.view.physicalSize = const Size(1400, 2000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

void setNarrowScreen(WidgetTester tester) {
  tester.view.physicalSize = const Size(420, 900);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

/// 320 x 640 logical pixels: the smallest phone size still common in the field.
void setSmallScreen(WidgetTester tester) {
  tester.view.physicalSize = const Size(320, 640);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

/// Fails with the offending widget when a tap target is smaller than [min].
void expectMinTapTargets(
  WidgetTester tester,
  Finder finder, {
  double min = 48,
}) {
  final elements = finder.evaluate().toList(growable: false);
  expect(elements, isNotEmpty, reason: 'Aucune cible tactile trouvée.');
  for (final element in elements) {
    final rect = tester.getRect(
      find.byElementPredicate((candidate) => candidate == element),
    );
    expect(
      rect.width,
      greaterThanOrEqualTo(min),
      reason: 'Cible trop étroite: $rect',
    );
    expect(
      rect.height,
      greaterThanOrEqualTo(min),
      reason: 'Cible trop basse: $rect',
    );
  }
}
