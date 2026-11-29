import 'package:flutter/material.dart';

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/data/session_store.dart';
import 'package:mon_agent_mobile/features/auth/presentation/login_screen.dart';

import '../../../support/test_helpers.dart';

SessionController controllerWith(
  Future<http.Response> Function(http.Request request) handler, {
  MemorySessionStore? store,
}) =>
    SessionController(
        repository: memoryRepository(MockClient(handler), store: store));

void main() {
  testWidgets('affiche l’écran de connexion MON-AGENT', (tester) async {
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );

    await tester.pumpWidget(wrapApp(LoginScreen(
      session: controller,
      apiConfigured: true,
    )));

    expect(find.text('MON-AGENT'), findsOneWidget);
    expect(find.text('Connexion'), findsOneWidget);
    expect(find.text('Adresse e-mail'), findsOneWidget);
    expect(find.text('Mot de passe'), findsOneWidget);
    expect(find.text('Se connecter'), findsOneWidget);
    expect(find.text('Créer un compte'), findsNothing);
  });

  testWidgets('valide les champs avant tout appel réseau', (tester) async {
    var calls = 0;
    final controller = controllerWith((request) async {
      calls++;
      return jsonResponse(<String, dynamic>{});
    });

    await tester.pumpWidget(wrapApp(LoginScreen(
      session: controller,
      apiConfigured: true,
    )));
    await tester.tap(find.text('Se connecter'));
    await tester.pump();

    expect(find.text('Adresse e-mail invalide.'), findsOneWidget);
    expect(find.text('8 caractères minimum.'), findsOneWidget);
    expect(calls, 0);
  });

  testWidgets('bloque une connexion sans URL API configurée', (tester) async {
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );

    await tester.pumpWidget(wrapApp(LoginScreen(
      session: controller,
      apiConfigured: false,
    )));
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Adresse e-mail'), 'agent@test.fr');
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Mot de passe'), 'password-123');
    await tester.tap(find.text('Se connecter'));
    await tester.pump();

    expect(find.textContaining('doit être configurée'), findsOneWidget);
    expect(controller.isAuthenticated, isFalse);
  });

  testWidgets('connecte l’utilisateur et persiste la session', (tester) async {
    final store = MemorySessionStore();
    final payload = sessionPayload(displayName: 'Camille Martin');
    final controller = controllerWith(
      (request) async {
        expect(request.url.path, '/api/v1/auth/login');
        return jsonResponse(payload);
      },
      store: store,
    );

    await tester.pumpWidget(wrapApp(LoginScreen(
      session: controller,
      apiConfigured: true,
    )));
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Adresse e-mail'),
        'camille@test.fr');
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Mot de passe'), 'password-123');
    await tester.tap(find.text('Se connecter'));
    await tester.pumpAndSettle();

    expect(controller.isAuthenticated, isTrue);
    expect(controller.session?.displayName, 'Camille Martin');
    expect(await store.readToken(), payload['access_token']);
  });

  testWidgets('affiche le message d’erreur renvoyé par le serveur',
      (tester) async {
    final controller = controllerWith(
      (request) async =>
          http.Response(jsonEncode({'detail': 'Identifiants invalides'}), 401),
    );

    await tester.pumpWidget(wrapApp(LoginScreen(
      session: controller,
      apiConfigured: true,
    )));
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Adresse e-mail'), 'agent@test.fr');
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Mot de passe'), 'password-123');
    await tester.tap(find.text('Se connecter'));
    await tester.pumpAndSettle();

    expect(find.text('Identifiants invalides'), findsOneWidget);
    expect(controller.isAuthenticated, isFalse);
  });

  testWidgets('le bouton œil bascule la visibilité du mot de passe',
      (tester) async {
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );

    await tester.pumpWidget(wrapApp(LoginScreen(
      session: controller,
      apiConfigured: true,
    )));

    expect(find.byTooltip('Afficher le mot de passe'), findsOneWidget);
    await tester.tap(find.byTooltip('Afficher le mot de passe'));
    await tester.pump();
    expect(find.byTooltip('Masquer le mot de passe'), findsOneWidget);
  });
}
