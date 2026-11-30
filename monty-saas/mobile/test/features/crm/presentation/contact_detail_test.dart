import 'package:flutter/material.dart';

import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';
import 'package:mon_agent_mobile/features/crm/data/crm_repository.dart';
import 'package:mon_agent_mobile/features/crm/domain/crm_api_models.dart';
import 'package:mon_agent_mobile/features/crm/presentation/contact_detail_screen.dart';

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

Map<String, dynamic> contactJson() => <String, dynamic>{
      'id': 'c-1',
      'full_name': 'Camille Martin',
      'role': 'BUYER',
      'city': 'Montpellier',
      'email': 'camille@example.test',
      'phone': '+33600000000',
      'budget_euro': 250000,
      'legal_basis': 'Consentement explicite',
      'consent_granted': true,
      'retention_until': '2000-01-01',
      'created_at': '2026-01-01T10:00:00Z',
      'last_contact_at': '2026-11-01T10:00:00Z',
      'has_missing_docs': true,
      'pending_offer_days': 3,
      'last_visit_days_ago': 12,
    };

void main() {
  testWidgets('affiche la fiche complète et les notes privées', (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        return jsonResponse(<String, dynamic>{
          'notes': [
            {
              'id': 'n-1',
              'content': 'Note confidentielle',
              'created_at': '2026-11-01T09:00:00Z',
            }
          ],
        });
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'c-1',
    )));
    await tester.pumpAndSettle();

    expect(find.text('Camille Martin'), findsOneWidget);
    expect(find.text('camille@example.test'), findsOneWidget);
    expect(find.text('250 000 €'), findsOneWidget);
    expect(find.text('Consentement explicite'), findsOneWidget);
    expect(find.text('À compléter'), findsOneWidget);
    expect(find.text('3 jour(s)'), findsOneWidget);
    expect(find.text('Il y a 12 jour(s)'), findsOneWidget);
    expect(find.text('Note confidentielle'), findsOneWidget);
    expect(find.textContaining('durée de conservation est dépassée'),
        findsOneWidget);
  });

  testWidgets('ajoute une note privée puis recharge la liste', (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final notes = <Map<String, dynamic>>[];
    Map<String, dynamic>? posted;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        if (request.method == 'POST') {
          posted = jsonDecode(request.body) as Map<String, dynamic>;
          notes.add({
            'id': 'n-2',
            'content': posted!['content'],
            'created_at': '2026-11-02T09:00:00Z',
          });
          return jsonResponse(notes.last, 201);
        }
        return jsonResponse(<String, dynamic>{'notes': notes});
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'c-1',
    )));
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(OutlinedButton, 'Note privée'));
    await tester.pumpAndSettle();
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Contenu de la note *'),
        'Appel de suivi');
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();

    expect(posted?['content'], 'Appel de suivi');
    expect(find.text('Appel de suivi'), findsOneWidget);
    expect(find.text('Note privée ajoutée.'), findsOneWidget);
  });

  testWidgets('ajoute un échange avec le canal par défaut', (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    Map<String, dynamic>? posted;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        return jsonResponse(<String, dynamic>{'notes': <Object>[]});
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/exchanges') {
        posted = jsonDecode(request.body) as Map<String, dynamic>;
        return jsonResponse(<String, dynamic>{'id': 'e-1'}, 201);
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'c-1',
    )));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Ajouter un échange'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, 'Compte rendu *'),
        'Appel de qualification');
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();

    expect(posted?['channel'], 'CALL');
    expect(posted?['summary'], 'Appel de qualification');
    expect(find.textContaining('Échange enregistré'), findsOneWidget);
  });

  testWidgets('masque les notes si le rôle n’a pas la permission',
      (tester) async {
    setTallScreen(tester);
    final controller = await signedInController(
      role: 'ASSISTANT',
      permissions: const <String>['crm:read', 'crm:write'],
    );
    addTearDown(controller.dispose);
    var notesCalls = 0;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        notesCalls++;
        return jsonResponse(<String, dynamic>{'notes': <Object>[]});
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'c-1',
    )));
    await tester.pumpAndSettle();

    expect(
        find.text('Votre rôle ne permet pas de consulter les notes privées.'),
        findsOneWidget);
    expect(find.widgetWithText(OutlinedButton, 'Note privée'), findsNothing);
    expect(notesCalls, 0);
  });

  testWidgets('affiche l’erreur quand le contact est introuvable',
      (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final repository = crmRepository(
      (request) async =>
          jsonResponse(<String, dynamic>{'contacts': <Object>[]}),
    );

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'missing',
    )));
    await tester.pumpAndSettle();

    expect(find.textContaining('introuvable'), findsOneWidget);
    expect(find.text('Réessayer'), findsOneWidget);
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
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        return jsonResponse(<String, dynamic>{'notes': <Object>[]});
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(
      ContactDetailScreen(
        session: controller,
        repository: repository,
        contactId: 'c-1',
      ),
      textScaler: const TextScaler.linear(2),
    ));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expectMinTapTargets(tester, find.byType(IconButton));
  });

  testWidgets('signale un 403 sur les notes privées', (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      if (request.url.path == '/api/v1/crm/contacts/c-1/private-notes') {
        return http.Response('{"detail":"forbidden"}', 403);
      }
      return http.Response('{}', 404);
    });

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'c-1',
    )));
    await tester.pumpAndSettle();

    expect(
      find.text('Notes privées non autorisées pour votre rôle.'),
      findsOneWidget,
    );
    expect(find.text('Réessayer'), findsOneWidget);
  });

  testWidgets('ne met pas à jour un écran déjà fermé pendant le chargement',
      (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final pending = Completer<void>();
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        await pending.future;
        return jsonResponse(<String, dynamic>{
          'contacts': [contactJson()],
        });
      }
      return jsonResponse(<String, dynamic>{'notes': <Object>[]});
    });

    await tester.pumpWidget(wrapApp(ContactDetailScreen(
      session: controller,
      repository: repository,
      contactId: 'c-1',
      initialContact: CrmContact.fromJson(contactJson()),
    )));
    await tester.pump();

    await tester.pumpWidget(wrapApp(const SizedBox.shrink()));
    pending.complete();
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
  });

  testWidgets('une réponse lente n’écrase pas la fiche suivante',
      (tester) async {
    setTallScreen(tester);
    final controller = await signedInController();
    addTearDown(controller.dispose);
    final slow = Completer<void>();
    var contactsCalls = 0;
    final repository = crmRepository((request) async {
      if (request.url.path == '/api/v1/crm/contacts') {
        contactsCalls++;
        if (contactsCalls == 1) {
          // The first lookup is held back to simulate a slow response.
          await slow.future;
        }
        return jsonResponse(<String, dynamic>{
          'contacts': [
            contactJson(),
            <String, dynamic>{
              'id': 'c-2',
              'full_name': 'Bruno Petit',
              'role': 'SELLER',
              'consent_granted': true,
            },
          ],
        });
      }
      return jsonResponse(<String, dynamic>{'notes': <Object>[]});
    });

    Widget build(String contactId) => wrapApp(ContactDetailScreen(
          session: controller,
          repository: repository,
          contactId: contactId,
        ));

    await tester.pumpWidget(build('c-1'));
    await tester.pump();

    await tester.pumpWidget(build('c-2'));
    slow.complete();
    await tester.pumpAndSettle();

    expect(find.text('Bruno Petit'), findsOneWidget);
    expect(find.text('Camille Martin'), findsNothing);
  });
}
