import 'package:flutter/material.dart';

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/presentation/register_screen.dart';

import '../../../support/test_helpers.dart';

SessionController controllerWith(
  Future<http.Response> Function(http.Request request) handler,
) =>
    SessionController(repository: memoryRepository(MockClient(handler)));

Future<void> fillCommonFields(WidgetTester tester) async {
  await tester.enterText(
      find.widgetWithText(TextFormField, 'Nom affiché *'), 'Camille Martin');
  await tester.enterText(find.widgetWithText(TextFormField, 'Adresse e-mail *'),
      'camille@example.test');
  await tester.enterText(
      find.widgetWithText(TextFormField, 'Mot de passe *'), 'password-123');
  await tester.enterText(
      find.widgetWithText(TextFormField, 'Confirmer le mot de passe *'),
      'password-123');
}

void main() {
  testWidgets('valide les champs obligatoires', (tester) async {
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );

    await tester.pumpWidget(wrapApp(RegisterScreen(session: controller)));
    await tester.ensureVisible(find.text('Créer mon compte'));
    await tester.tap(find.text('Créer mon compte'));
    await tester.pump();

    expect(find.text('Nom d’agence obligatoire.'), findsOneWidget);
    expect(find.text('Nom affiché obligatoire.'), findsOneWidget);
    expect(find.text('Adresse e-mail invalide.'), findsOneWidget);
    expect(find.text('8 caractères minimum.'), findsOneWidget);
  });

  testWidgets('bascule vers le profil client', (tester) async {
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );

    await tester.pumpWidget(wrapApp(RegisterScreen(session: controller)));
    expect(find.text('Nom de l’agence *'), findsOneWidget);

    await tester.tap(find.text('Client'));
    await tester.pumpAndSettle();

    expect(find.text('Nom de l’agence *'), findsNothing);
    expect(find.text('Profil'), findsOneWidget);
    expect(find.text('Acquéreur'), findsOneWidget);
  });

  testWidgets('crée un compte agence via /auth/register', (tester) async {
    late Map<String, dynamic> payload;
    final controller = controllerWith((request) async {
      expect(request.url.path, '/api/v1/auth/register');
      payload = jsonDecode(request.body) as Map<String, dynamic>;
      return jsonResponse(
        sessionPayload(role: 'DIRECTOR', permissions: agencyPermissions),
        201,
      );
    });

    await tester.pumpWidget(wrapApp(RegisterScreen(session: controller)));
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Nom de l’agence *'), 'Agence Test');
    await tester.enterText(find.widgetWithText(TextFormField, 'Ville'), 'Lyon');
    await fillCommonFields(tester);
    await tester.ensureVisible(find.text('Créer mon compte'));
    await tester.tap(find.text('Créer mon compte'));
    await tester.pumpAndSettle();

    expect(payload['agency_name'], 'Agence Test');
    expect(payload['city'], 'Lyon');
    expect(payload['country_code'], 'FR');
    expect(controller.isAuthenticated, isTrue);
    expect(controller.session?.role, 'DIRECTOR');
  });

  testWidgets('crée un compte client via /auth/register-client',
      (tester) async {
    late Map<String, dynamic> payload;
    final controller = controllerWith((request) async {
      expect(request.url.path, '/api/v1/auth/register-client');
      payload = jsonDecode(request.body) as Map<String, dynamic>;
      return jsonResponse(sessionPayload(role: 'BUYER'), 201);
    });

    await tester.pumpWidget(wrapApp(RegisterScreen(session: controller)));
    await tester.tap(find.text('Client'));
    await tester.pumpAndSettle();
    await fillCommonFields(tester);
    await tester.ensureVisible(find.text('Créer mon compte'));
    await tester.tap(find.text('Créer mon compte'));
    await tester.pumpAndSettle();

    expect(payload['role'], 'BUYER');
    expect(payload['country_code'], 'FR');
    expect(controller.isAuthenticated, isTrue);
  });

  testWidgets('signale des mots de passe différents', (tester) async {
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );

    await tester.pumpWidget(wrapApp(RegisterScreen(session: controller)));
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Mot de passe *'), 'password-123');
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Confirmer le mot de passe *'),
        'password-456');
    await tester.ensureVisible(find.text('Créer mon compte'));
    await tester.tap(find.text('Créer mon compte'));
    await tester.pump();

    expect(
        find.text('Les mots de passe ne correspondent pas.'), findsOneWidget);
  });

  testWidgets('reste utilisable sur petit écran avec texte agrandi',
      (tester) async {
    setSmallScreen(tester);
    final controller = controllerWith(
      (request) async => jsonResponse(<String, dynamic>{}),
    );
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(
      RegisterScreen(session: controller),
      textScaler: const TextScaler.linear(2),
    ));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expectMinTapTargets(tester, find.byType(SegmentedButton<RegisterMode>));

    await tester.ensureVisible(find.text('Client'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Client'));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Profil'), findsOneWidget);
    expect(find.text('Pays'), findsOneWidget);
    expectMinTapTargets(
        tester, find.byType(DropdownButtonFormField<String>).first);
  });
}
