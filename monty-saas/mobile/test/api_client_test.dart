import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';

void main() {
  group('authentication contract', () {
    test('login respecte le contrat FastAPI', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test/',
        client: MockClient((request) async {
          expect(request.url.path, '/api/v1/auth/login');
          expect(request.method, 'POST');
          expect(jsonDecode(request.body),
              {'email': 'agent@example.test', 'password': 'password-123'});
          return http.Response(
            jsonEncode({
              'access_token': 'signed.jwt.token',
              'user_id': 'user-1',
              'agency_id': 'agency-1',
              'role': 'AGENT',
              'permissions': ['crm:read'],
            }),
            200,
          );
        }),
      );
      final response = await client.login(
        email: ' agent@example.test ',
        password: 'password-123',
      );
      expect(response['access_token'], 'signed.jwt.token');
      client.accessToken = response['access_token'] as String;
      expect(client.accessToken, 'signed.jwt.token');
      client.close();
    });

    test('registerAgency et registerClient envoient les champs attendus',
        () async {
      final requests = <String, Map<String, dynamic>>{};
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        retries: 0,
        client: MockClient((request) async {
          requests[request.url.path] =
              jsonDecode(request.body) as Map<String, dynamic>;
          return http.Response(jsonEncode({'access_token': 'jwt'}), 201);
        }),
      );

      await client.registerAgency(
        agencyName: ' Agence Lyon ',
        email: 'director@example.test',
        password: 'password-123',
        displayName: ' Directeur ',
        city: 'Lyon',
        countryCode: 'FR',
      );
      await client.registerClient(
        email: 'buyer@example.test',
        password: 'password-123',
        displayName: 'Acheteur',
        role: 'BUYER',
        countryCode: 'PT',
      );

      expect(requests['/api/v1/auth/register'], {
        'agency_name': 'Agence Lyon',
        'email': 'director@example.test',
        'password': 'password-123',
        'display_name': 'Directeur',
        'city': 'Lyon',
        'country_code': 'FR',
      });
      expect(requests['/api/v1/auth/register-client'], {
        'email': 'buyer@example.test',
        'password': 'password-123',
        'display_name': 'Acheteur',
        'role': 'BUYER',
        'country_code': 'PT',
      });
      client.close();
    });

    test('current user envoie le bearer et signale une session expirée',
        () async {
      var unauthorizedCalls = 0;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async {
          expect(request.headers['authorization'], 'Bearer expired-token');
          return http.Response('{"detail":"Session invalide"}', 401);
        }),
      )..onUnauthorized = () => unauthorizedCalls++;
      client.accessToken = 'expired-token';

      await expectLater(
        client.currentUser(),
        throwsA(isA<ApiException>()
            .having((e) => e.statusCode, 'statusCode', 401)
            .having((e) => e.kind, 'kind', ApiErrorKind.unauthorized)
            .having((e) => e.message, 'message', 'Session invalide')),
      );
      expect(unauthorizedCalls, 1);
      client.close();
    });

    test('un 401 non authentifié ne déclenche pas la déconnexion globale',
        () async {
      var unauthorizedCalls = 0;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async =>
            http.Response('{"detail":"Identifiants invalides"}', 401)),
      )..onUnauthorized = () => unauthorizedCalls++;

      await expectLater(
        client.login(email: 'bad@example.test', password: 'bad-password'),
        throwsA(isA<ApiException>()
            .having((e) => e.statusCode, 'statusCode', 401)
            .having((e) => e.message, 'message', 'Identifiants invalides')),
      );
      expect(unauthorizedCalls, 0);
      client.close();
    });
  });

  group('error mapping', () {
    test('403 est classé forbidden avec le détail serveur', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async =>
            http.Response('{"detail":"Permission refusée"}', 403)),
      )..accessToken = 'jwt';

      await expectLater(
        client.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.forbidden)
            .having((e) => e.message, 'message', 'Permission refusée')),
      );
      client.close();
    });

    test('422 agrège les messages de validation FastAPI', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async => http.Response(
              jsonEncode({
                'detail': [
                  {
                    'loc': ['body', 'email'],
                    'msg': 'invalid email'
                  },
                  {
                    'loc': ['body', 'password'],
                    'msg': 'too short'
                  },
                ],
              }),
              422,
            )),
      );

      await expectLater(
        client.login(email: 'bad', password: 'short'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.validation)
            .having((e) => e.message, 'message', 'invalid email • too short')),
      );
      client.close();
    });

    test('500 est classé server et retryable', () async {
      var calls = 0;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        retries: 0,
        client: MockClient((request) async {
          calls++;
          return http.Response('{"detail":"boom"}', 500);
        }),
      )..accessToken = 'jwt';

      await expectLater(
        client.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.server)
            .having((e) => e.isRetryable, 'isRetryable', isTrue)),
      );
      expect(calls, 1);
      client.close();
    });

    test('une réponse JSON illisible est signalée', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async => http.Response('<html>', 200)),
      )..accessToken = 'jwt';

      await expectLater(
        client.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.decoding)),
      );
      client.close();
    });

    test('un tableau JSON inattendu est signalé', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async => http.Response('[1,2]', 200)),
      )..accessToken = 'jwt';

      await expectLater(
        client.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.decoding)),
      );
      client.close();
    });

    test('réponse vide sur succès retourne une map vide', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async => http.Response('', 200)),
      )..accessToken = 'jwt';

      expect(
        await client.postJson('/api/v1/crm/followups/1/complete'),
        isEmpty,
      );
      client.close();
    });

    test('POST sans body n’envoie pas de contenu ni de Content-Type', () async {
      late http.Request captured;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async {
          captured = request;
          return http.Response('{}', 200);
        }),
      )..accessToken = 'jwt';

      await client.postJson('/api/v1/crm/followups/1/complete');
      expect(captured.body, isEmpty);
      expect(captured.headers.containsKey('Content-Type'), isFalse);
      client.close();
    });
  });

  group('resilience', () {
    test('GET réessaie une fois sur erreur réseau transitoire', () async {
      var calls = 0;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        retries: 1,
        client: MockClient((request) async {
          calls++;
          throw http.ClientException('offline');
        }),
      )..accessToken = 'jwt';

      await expectLater(
        client.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.network)
            .having((e) => e.isRetryable, 'isRetryable', isTrue)),
      );
      expect(calls, 2);
      client.close();
    });

    test('POST ne réessaie jamais', () async {
      var calls = 0;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        retries: 3,
        client: MockClient((request) async {
          calls++;
          throw http.ClientException('offline');
        }),
      )..accessToken = 'jwt';

      await expectLater(
        client.postJson('/api/v1/crm/contacts', body: const {'full_name': 'X'}),
        throwsA(isA<ApiException>()),
      );
      expect(calls, 1);
      client.close();
    });

    test('un timeout est classé timeout', () async {
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        timeout: const Duration(milliseconds: 10),
        retries: 0,
        client: MockClient((request) async {
          await Future<void>.delayed(const Duration(milliseconds: 100));
          return http.Response('{}', 200);
        }),
      )..accessToken = 'jwt';

      await expectLater(
        client.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.timeout)),
      );
      client.close();
    });

    test('les paramètres de requête sont encodés', () async {
      late Uri captured;
      final client = ApiClient(
        baseUrl: 'https://api.example.test',
        client: MockClient((request) async {
          captured = request.url;
          return http.Response('{"contacts":[]}', 200);
        }),
      )..accessToken = 'jwt';

      await client.getJson('/api/v1/crm/contacts', query: {
        'query': 'Marie Élise',
        'role': 'BUYER',
      });
      expect(captured.queryParameters['query'], 'Marie Élise');
      expect(captured.queryParameters['role'], 'BUYER');
      client.close();
    });
  });
}
