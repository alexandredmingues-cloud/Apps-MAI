import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';
import 'package:mon_agent_mobile/features/crm/data/crm_repository.dart';
import 'package:mon_agent_mobile/features/crm/domain/crm_api_models.dart';

CrmRepository repositoryFor(
  Future<http.Response> Function(http.Request request) handler,
) {
  final api = ApiClient(
    baseUrl: 'https://api.example.test',
    client: MockClient(handler),
    retries: 0,
  )..accessToken = 'jwt';
  return CrmRepository(api);
}

void main() {
  test('lit les contacts avec recherche, filtre et bearer', () async {
    final repository = repositoryFor((request) async {
      expect(request.url.path, '/api/v1/crm/contacts');
      expect(request.headers['authorization'], 'Bearer jwt');
      expect(request.url.queryParameters['query'], 'Camille');
      expect(request.url.queryParameters['role'], 'BUYER');
      return http.Response(
        jsonEncode({
          'count': 1,
          'contacts': [
            {
              'id': 'c-1',
              'full_name': 'Camille Martin',
              'role': 'BUYER',
              'city': 'Montpellier',
              'budget_euro': 250000,
              'consent_granted': true,
              'retention_until': '2027-01-01',
              'last_contact_at': '2026-11-01T10:00:00Z',
              'has_missing_docs': true,
              'pending_offer_days': 4,
              'last_visit_days_ago': 9,
            }
          ],
        }),
        200,
      );
    });

    final contacts =
        await repository.contacts(query: ' Camille ', role: CrmRole.buyer);

    expect(contacts.single.fullName, 'Camille Martin');
    expect(contacts.single.roleLabel, 'Acquéreur');
    expect(contacts.single.hasMissingDocs, isTrue);
    expect(contacts.single.pendingOfferDays, 4);
    expect(contacts.single.lastVisitDaysAgo, 9);
    expect(contacts.single.consentGranted, isTrue);
  });

  test('contactById retrouve un contact via la liste du tenant', () async {
    final repository = repositoryFor((request) async => http.Response(
          jsonEncode({
            'contacts': [
              {'id': 'a', 'full_name': 'A', 'role': 'LEAD'},
              {'id': 'b', 'full_name': 'B', 'role': 'SELLER'},
            ],
          }),
          200,
        ));

    final contact = await repository.contactById('b');
    expect(contact?.fullName, 'B');
    expect(await repository.contactById('missing'), isNull);
  });

  test('la création transmet les champs au format API snake_case', () async {
    final repository = repositoryFor((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/crm/contacts');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['full_name'], 'Alex Agent');
      expect(body['role'], 'SELLER');
      expect(body['consent_granted'], false);
      expect(body['country_code'], 'PT');
      expect(body['budget_euro'], 315000);
      expect(body['legal_basis'], 'Intérêt légitime');
      return http.Response(
        jsonEncode({'id': 'c-2', 'full_name': 'Alex Agent', 'role': 'SELLER'}),
        201,
      );
    });

    final contact = await repository.createContact(
      fullName: ' Alex Agent ',
      role: 'SELLER',
      consentGranted: false,
      countryCode: 'PT',
      budgetEuro: 315000,
      legalBasis: 'Intérêt légitime',
    );
    expect(contact.id, 'c-2');
  });

  test('addExchange transmet le canal de l’énumération', () async {
    final repository = repositoryFor((request) async {
      expect(request.url.path, '/api/v1/crm/contacts/c-1/exchanges');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['channel'], 'VISIT');
      expect(body['summary'], 'Visite appartement');
      return http.Response('{"id":"e-1"}', 201);
    });

    await repository.addExchange(
      'c-1',
      ' Visite appartement ',
      channel: ExchangeChannel.visit,
    );
  });

  test('notes privées : lecture et écriture', () async {
    final requests = <String>[];
    final repository = repositoryFor((request) async {
      requests.add('${request.method} ${request.url.path}');
      if (request.method == 'GET') {
        return http.Response(
          jsonEncode({
            'notes': [
              {
                'id': 'n-1',
                'contact_id': 'c-1',
                'content': 'Note existante',
                'created_at': '2026-11-01T09:00:00Z',
              }
            ],
          }),
          200,
        );
      }
      expect(jsonDecode(request.body)['content'], 'Nouvelle note');
      return http.Response(
        jsonEncode({'id': 'n-2', 'content': 'Nouvelle note'}),
        201,
      );
    });

    final notes = await repository.privateNotes('c-1');
    expect(notes.single.content, 'Note existante');
    final created = await repository.addPrivateNote('c-1', ' Nouvelle note ');
    expect(created.id, 'n-2');
    expect(requests, <String>[
      'GET /api/v1/crm/contacts/c-1/private-notes',
      'POST /api/v1/crm/contacts/c-1/private-notes',
    ]);
  });

  test('les relances lisent due_date et se terminent sans body', () async {
    final repository = repositoryFor((request) async {
      if (request.method == 'GET') {
        expect(request.url.path, '/api/v1/crm/followups/auto');
        return http.Response(
          jsonEncode({
            'count': 1,
            'tasks': [
              {
                'id': 't-1',
                'title': 'Relancer',
                'contact_id': 'c-1',
                'contact_name': 'Camille',
                'reason': 'Devis envoyé',
                'priority': 'HIGH',
                'due_date': '2026-11-27',
                'is_auto_generated': true,
                'completed': false,
              }
            ],
          }),
          200,
        );
      }
      expect(request.url.path, '/api/v1/crm/followups/t-1/complete');
      return http.Response('{"id":"t-1","completed":true}', 200);
    });

    final tasks = await repository.automaticFollowUps();
    expect(tasks.single.dueAt, '2026-11-27');
    expect(tasks.single.reason, 'Devis envoyé');
    expect(tasks.single.priorityLabel, 'Haute');
    expect(tasks.single.autoGenerated, isTrue);
    await repository.completeFollowUp('t-1');
  });

  test('une liste de contacts invalide est rejetée', () async {
    final repository = repositoryFor(
      (request) async => http.Response('{"contacts":"bad"}', 200),
    );

    await expectLater(
      repository.contacts(),
      throwsA(isA<ApiException>()
          .having((e) => e.kind, 'kind', ApiErrorKind.decoding)),
    );
  });
}
