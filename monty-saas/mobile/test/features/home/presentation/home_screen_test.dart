import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/data/session_repository.dart';
import 'package:mon_agent_mobile/features/auth/data/session_store.dart';
import 'package:mon_agent_mobile/features/home/presentation/home_screen.dart';

import '../../../support/test_helpers.dart';

void main() {
  testWidgets('affiche le profil, les modules et active le CRM selon le rôle',
      (tester) async {
    final controller = await signedInController(
      displayName: 'Camille Martin',
      agencyName: 'Agence Test',
      role: 'DIRECTOR',
      permissions: agencyPermissions,
    );
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(HomeScreen(
      session: controller,
      onOpenCrm: () {},
    )));

    expect(find.text('Bonjour Camille Martin'), findsOneWidget);
    expect(find.text('Directeur d’agence'), findsOneWidget);
    expect(find.text('Agence Test'), findsOneWidget);
    expect(find.text('CRM & Contacts'), findsOneWidget);
    expect(find.text('Votre espace immobilier'), findsOneWidget);
    expect(find.text('Bientôt disponible'), findsNWidgets(4));
    expect(find.text('Votre rôle n’ouvre pas le module CRM.'), findsNothing);
  });

  testWidgets('ouvre le CRM quand le rôle est autorisé', (tester) async {
    var opened = 0;
    final controller = await signedInController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(HomeScreen(
      session: controller,
      onOpenCrm: () => opened++,
    )));
    await tester.tap(find.text('CRM & Contacts'));
    await tester.pumpAndSettle();

    expect(opened, 1);
  });

  testWidgets('verrouille le CRM pour un acquéreur', (tester) async {
    var opened = 0;
    final controller = await signedInController(
      role: 'BUYER',
      permissions: buyerPermissions,
      displayName: 'Client Test',
    );
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(HomeScreen(
      session: controller,
      onOpenCrm: () => opened++,
    )));

    expect(find.text('Votre rôle n’ouvre pas le module CRM.'), findsOneWidget);
    await tester.tap(find.text('CRM & Contacts'));
    await tester.pumpAndSettle();
    expect(opened, 0);
  });

  testWidgets('demande confirmation avant la déconnexion', (tester) async {
    var signedOut = 0;
    final controller = await signedInController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(HomeScreen(
      session: controller,
      onSignOut: () async => signedOut++,
    )));
    await tester.tap(find.byTooltip('Déconnexion'));
    await tester.pumpAndSettle();
    expect(
        find.text(
            'La session locale sera effacée sur cet appareil. Confirmer ?'),
        findsOneWidget);

    await tester.tap(find.text('Se déconnecter'));
    await tester.pumpAndSettle();
    expect(signedOut, 1);
  });

  testWidgets('reste lisible en mobile étroit et en grand écran',
      (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);

    setNarrowScreen(tester);
    await tester.pumpWidget(wrapApp(HomeScreen(session: controller)));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);

    setWideScreen(tester);
    await tester.pumpWidget(wrapApp(HomeScreen(session: controller)));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });

  testWidgets('affiche la bannière hors connexion quand la session est locale',
      (tester) async {
    final store = MemorySessionStore(
      token: fakeJwt(
        expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
      ),
      profile: <String, dynamic>{
        'display_name': 'Profil Local',
        'role': 'AGENT',
        'permissions': agentPermissions,
      },
    );
    final controller = SessionController(
      repository: SessionRepository(
        api: ApiClient(
          baseUrl: 'https://api.example.test',
          client: MockClient(
              (request) async => throw http.ClientException('offline')),
          retries: 0,
        ),
        store: store,
      ),
    );
    addTearDown(controller.dispose);
    await controller.restore();

    await tester.pumpWidget(wrapApp(HomeScreen(session: controller)));
    await tester.pumpAndSettle();

    expect(find.text('Hors ligne'), findsWidgets);
    expect(find.textContaining('Mode hors connexion'), findsOneWidget);
  });

  testWidgets('petit écran et texte agrandi restent sans débordement',
      (tester) async {
    setSmallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(
      HomeScreen(session: controller),
      textScaler: const TextScaler.linear(2),
    ));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expectMinTapTargets(tester, find.byType(IconButton));
  });

  testWidgets('expose le module CRM et les actions avec des libellés clairs',
      (tester) async {
    final handle = tester.ensureSemantics();
    final controller = await signedInController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(wrapApp(HomeScreen(
      session: controller,
      onOpenCrm: () {},
    )));
    await tester.pumpAndSettle();

    expect(
      find.bySemanticsLabel(RegExp('CRM & Contacts')),
      findsOneWidget,
    );
    final logout = tester.semantics.find(find.byTooltip('Déconnexion'));
    final data = logout.getSemanticsData();
    expect(data.tooltip, 'Déconnexion');
    expect(data.hasAction(SemanticsAction.tap), isTrue);
    handle.dispose();
    expectMinTapTargets(tester, find.byTooltip('Déconnexion'));
  });
}
