import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/app/app.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';

import '../support/test_helpers.dart';

Map<String, dynamic> contactJson() => <String, dynamic>{
      'id': 'c-1',
      'full_name': 'Camille Martin',
      'role': 'BUYER',
      'city': 'Montpellier',
    };

Future<SessionController> authenticatedController({
  Future<http.Response> Function(http.Request request)? crmHandler,
}) async {
  final controller = SessionController(
    repository: memoryRepository(MockClient((request) async {
      if (request.url.path == '/api/v1/auth/login') {
        return jsonResponse(sessionPayload(displayName: 'Camille Martin'));
      }
      if (crmHandler != null) return crmHandler(request);
      return http.Response('{"detail":"unhandled"}', 404);
    })),
  );
  await controller.signIn('camille@example.test', 'password-123');
  return controller;
}

void main() {
  testWidgets('un visiteur non connecté voit la connexion', (tester) async {
    final controller = SessionController(
      repository: memoryRepository(
        MockClient((request) async => http.Response('{}', 200)),
      ),
    );
    addTearDown(controller.dispose);
    await controller.restore();

    await tester.pumpWidget(MonAgentApp(
      sessionController: controller,
      apiConfigured: true,
    ));
    await tester.pumpAndSettle();

    expect(find.text('Connexion'), findsOneWidget);
    expect(find.text('Se connecter'), findsOneWidget);
  });

  testWidgets('la connexion mène à l’accueil, puis le CRM et la fiche',
      (tester) async {
    final controller = await authenticatedController(
      crmHandler: (request) async {
        if (request.url.path == '/api/v1/crm/contacts') {
          return jsonResponse(<String, dynamic>{
            'contacts': [contactJson()],
          });
        }
        if (request.url.path == '/api/v1/crm/followups/auto') {
          return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
        }
        if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
          return jsonResponse(<String, dynamic>{'notes': <Object>[]});
        }
        return http.Response('{}', 404);
      },
    );
    addTearDown(controller.dispose);

    await tester.pumpWidget(MonAgentApp(
      sessionController: controller,
      apiConfigured: true,
    ));
    await tester.pumpAndSettle();
    expect(find.text('Bonjour Camille Martin'), findsOneWidget);

    await tester.tap(find.text('CRM & Contacts'));
    await tester.pumpAndSettle();
    expect(find.text('CRM & Contacts'), findsOneWidget);
    expect(find.text('Camille Martin'), findsOneWidget);

    await tester.tap(find.text('Camille Martin'));
    await tester.pumpAndSettle();
    expect(find.text('Fiche contact'), findsOneWidget);
    expect(find.text('Coordonnées'), findsOneWidget);

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('CRM & Contacts'), findsOneWidget);

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('Votre espace immobilier'), findsOneWidget);
  });

  testWidgets('ouvre l’inscription et revient à la connexion',
      (tester) async {
    final controller = SessionController(
      repository: memoryRepository(
        MockClient((request) async => http.Response('{}', 200)),
      ),
    );
    addTearDown(controller.dispose);
    await controller.restore();

    await tester.pumpWidget(MonAgentApp(
      sessionController: controller,
      apiConfigured: true,
    ));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Créer un compte'));
    await tester.pumpAndSettle();
    expect(find.text('Rejoindre MON-AGENT'), findsOneWidget);

    await tester.ensureVisible(find.text('J’ai déjà un compte'));
    await tester.tap(find.text('J’ai déjà un compte'));
    await tester.pumpAndSettle();
    expect(find.text('Connexion'), findsOneWidget);
  });

  testWidgets('une session expirée ramène à la connexion avec un message',
      (tester) async {
    final controller = await authenticatedController(
      crmHandler: (request) async =>
          http.Response('{"detail":"Session expirée"}', 401),
    );
    addTearDown(controller.dispose);

    await tester.pumpWidget(MonAgentApp(
      sessionController: controller,
      apiConfigured: true,
    ));
    await tester.pumpAndSettle();
    await tester.tap(find.text('CRM & Contacts'));
    await tester.pumpAndSettle();

    expect(find.text('Connexion'), findsOneWidget);
    expect(find.textContaining('session a expiré'), findsOneWidget);
  });

  testWidgets('la déconnexion revient à la connexion', (tester) async {
    final controller = await authenticatedController(
      crmHandler: (request) async => http.Response('{}', 404),
    );
    addTearDown(controller.dispose);

    await tester.pumpWidget(MonAgentApp(
      sessionController: controller,
      apiConfigured: true,
    ));
    await tester.pumpAndSettle();
    expect(find.text('Bonjour Camille Martin'), findsOneWidget);

    await tester.tap(find.byTooltip('Déconnexion'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Se déconnecter'));
    await tester.pumpAndSettle();

    expect(find.text('Connexion'), findsOneWidget);
  });
}
