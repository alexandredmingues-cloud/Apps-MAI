import 'package:flutter/material.dart';

import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/data/session_repository.dart';
import 'package:mon_agent_mobile/features/auth/data/session_store.dart';
import 'package:mon_agent_mobile/features/crm/data/crm_repository.dart';
import 'package:mon_agent_mobile/features/crm/presentation/crm_screen.dart';

import '../../../support/test_helpers.dart';

CrmRepository crmRepository(
  Future<http.Response> Function(http.Request request) handler,
) {
  final api = ApiClient(
    baseUrl: 'https://api.example.test',
    client: MockClient(handler),
    retries: 0,
  )..accessToken = 'jwt';
  return CrmRepository(api);
}

Map<String, dynamic> contactJson({
  String id = 'c-1',
  String name = 'Camille Martin',
  String role = 'BUYER',
}) =>
    <String, dynamic>{
      'id': id,
      'full_name': name,
      'role': role,
      'city': 'Montpellier',
      'email': 'camille@example.test',
      'budget_euro': 250000,
      'consent_granted': true,
    };

Map<String, dynamic> taskJson({String id = 't-1'}) => <String, dynamic>{
      'id': id,
      'title': 'Relancer le devis',
      'contact_id': 'c-1',
      'contact_name': 'Camille Martin',
      'reason': 'Devis envoyé',
      'priority': 'HIGH',
      'due_date': '2026-11-27',
    };

void main() {
  testWidgets('charge contacts et relances, puis ouvre la fiche en mobile',
      (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    String? openedContact;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/followups/auto') {
        return jsonResponse(<String, dynamic>{
          'tasks': [taskJson()],
        });
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
      onOpenContact: (id) => openedContact = id,
    )));
    await tester.pumpAndSettle();

    expect(find.text('Camille Martin'), findsOneWidget);
    expect(find.text('Relances (1)'), findsOneWidget);

    await tester.tap(find.text('Relances (1)'));
    await tester.pumpAndSettle();
    expect(find.text('Relancer le devis'), findsOneWidget);
    expect(find.textContaining('Devis envoyé'), findsOneWidget);

    await tester.tap(find.text('Contacts (1)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Camille Martin'));
    await tester.pumpAndSettle();
    expect(openedContact, 'c-1');
  });

  testWidgets('le filtre de rôle interroge le backend', (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    String? roleFilter;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        roleFilter = request.url.queryParameters['role'];
        return jsonResponse(<String, dynamic>{'contacts': <Object>[]});
      }
      return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Acquéreurs'));
    await tester.pumpAndSettle();

    expect(roleFilter, 'BUYER');
  });

  testWidgets('la recherche est temporisée avant appel réseau', (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    String? query;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        query = request.url.queryParameters['query'];
        return jsonResponse(<String, dynamic>{'contacts': <Object>[]});
      }
      return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
    )));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'Camille');
    await tester.pump(const Duration(milliseconds: 200));
    expect(query, isNull);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pumpAndSettle();
    expect(query, 'Camille');
  });

  testWidgets('crée un contact avec le consentement RGPD', (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    Map<String, dynamic>? posted;
    final repository = crmRepository((request) async {
      if (request.method == 'POST' &&
          request.url.path == '/api/v1/crm/contacts') {
        posted = jsonDecode(request.body) as Map<String, dynamic>;
        return jsonResponse(
            contactJson(id: 'c-new', name: 'Nouveau Contact'), 201);
      }
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson(id: 'c-new', name: 'Nouveau Contact')],
        });
      }
      return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
    )));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Nouveau contact'));
    await tester.pumpAndSettle();
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Nom complet *'), 'Nouveau Contact');
    await tester.enterText(
        find.widgetWithText(TextFormField, 'E-mail'), 'nouveau@example.test');
    await tester.tap(find.text('Créer'));
    await tester.pumpAndSettle();

    expect(posted?['full_name'], 'Nouveau Contact');
    expect(posted?['email'], 'nouveau@example.test');
    expect(posted?['consent_granted'], isTrue);
    expect(find.text('Nouveau Contact'), findsWidgets);
  });

  testWidgets('termine une relance automatique', (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    var completed = 0;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{'contacts': <Object>[]});
      }
      if (request.url.path == '/api/v1/crm/followups/auto') {
        return jsonResponse(<String, dynamic>{
          'tasks': [taskJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/followups/t-1/complete') {
        completed++;
        return jsonResponse(<String, dynamic>{'id': 't-1'});
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Relances (1)'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Terminer la relance'));
    await tester.pumpAndSettle();

    expect(completed, 1);
    expect(find.text('Relance terminée.'), findsOneWidget);
  });

  testWidgets('affiche une erreur et permet de réessayer', (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    var attempts = 0;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        attempts++;
        if (attempts == 1) {
          return http.Response('{"detail":"boom"}', 500);
        }
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
    )));
    await tester.pumpAndSettle();

    expect(find.text('boom'), findsOneWidget);
    await tester.tap(find.text('Réessayer'));
    await tester.pumpAndSettle();
    expect(find.text('Camille Martin'), findsOneWidget);
  });

  testWidgets('en grand écran, la fiche et les notes s’affichent à droite',
      (tester) async {
    setWideScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/followups/auto') {
        return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        return jsonResponse(<String, dynamic>{
          'notes': [
            {
              'id': 'n-1',
              'content': 'Note existante',
              'created_at': '2026-11-01T09:00:00Z'
            },
          ],
        });
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: controller,
      repository: repository,
    )));
    await tester.pumpAndSettle();

    expect(find.text('Sélectionnez un contact'), findsOneWidget);
    await tester.tap(find.text('Camille Martin'));
    await tester.pumpAndSettle();

    expect(find.text('Coordonnées'), findsOneWidget);
    expect(find.text('Note existante'), findsOneWidget);
  });

  testWidgets('affiche le bandeau hors ligne sans bloquer la liste',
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
    final session = SessionController(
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
    addTearDown(session.dispose);
    await session.restore();
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(CrmScreen(
      session: session,
      repository: repository,
    )));
    await tester.pumpAndSettle();

    expect(find.textContaining('Mode hors connexion'), findsOneWidget);
    expect(find.text('Camille Martin'), findsOneWidget);
  });

  testWidgets('petit écran et texte agrandi restent sans débordement',
      (tester) async {
    setSmallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      return jsonResponse(<String, dynamic>{
        'tasks': [taskJson()],
      });
    });

    await tester.pumpWidget(wrapApp(
      CrmScreen(session: controller, repository: repository),
      textScaler: const TextScaler.linear(2),
    ));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expectMinTapTargets(tester, find.byType(IconButton));
    expectMinTapTargets(tester, find.byType(ChoiceChip).first);
  });

  testWidgets('une réponse lente n’écrase pas une recherche plus récente',
      (tester) async {
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final slowSearch = Completer<void>();
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        final role = request.url.queryParameters['role'];
        final query = request.url.queryParameters['query'] ?? '';
        if (role == 'BUYER') {
          return jsonResponse(<String, dynamic>{
            'contacts': [
              contactJson(id: 'c-fast', name: 'Acheteur Récent', role: 'BUYER'),
            ],
          });
        }
        if (query == 'dupont') {
          await slowSearch.future;
          return jsonResponse(<String, dynamic>{
            'contacts': [
              contactJson(id: 'c-slow', name: 'Dupont Obsolète', role: 'LEAD'),
            ],
          });
        }
        return jsonResponse(<String, dynamic>{'contacts': <Object>[]});
      }
      return jsonResponse(<String, dynamic>{'tasks': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(
      CrmScreen(session: controller, repository: repository),
    ));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField), 'dupont');
    await tester.pump(const Duration(milliseconds: 400));
    expect(find.text('Dupont Obsolète'), findsNothing);

    await tester.tap(find.widgetWithText(ChoiceChip, 'Acquéreurs'));
    await tester.pumpAndSettle();
    expect(find.text('Acheteur Récent'), findsOneWidget);

    slowSearch.complete();
    await tester.pumpAndSettle();

    expect(find.text('Acheteur Récent'), findsOneWidget);
    expect(find.text('Dupont Obsolète'), findsNothing);
  });
}
