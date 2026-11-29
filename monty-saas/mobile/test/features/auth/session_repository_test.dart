import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/core/network/api_client.dart';
import 'package:mon_agent_mobile/features/auth/data/session_repository.dart';
import 'package:mon_agent_mobile/features/auth/data/session_store.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/domain/session.dart';

import '../../support/test_helpers.dart';

void main() {
  group('signIn', () {
    test('persiste le jeton et le profil sans exposer le jeton au profil',
        () async {
      final store = MemorySessionStore();
      final payload = sessionPayload(displayName: 'Camille Martin');
      final repository = memoryRepository(
        MockClient((request) async {
          expect(request.url.path, '/api/v1/auth/login');
          return jsonResponse(payload);
        }),
        store: store,
      );

      final session =
          await repository.signIn('camille@example.test', 'password-123');

      expect(session.displayName, 'Camille Martin');
      expect(await store.readToken(), payload['access_token']);
      final profile = await store.readProfile();
      expect(profile?['display_name'], 'Camille Martin');
      expect(profile?.containsKey('access_token'), isFalse);
      expect(repository.api.accessToken, payload['access_token']);
    });

    test('refuse une réponse sans jeton', () async {
      final repository = memoryRepository(
        MockClient((request) async => jsonResponse({'user_id': 'u1'})),
      );

      await expectLater(
        repository.signIn('a@example.test', 'password-123'),
        throwsA(isA<ApiException>()
            .having((e) => e.message, 'message', contains('jeton'))),
      );
    });
  });

  group('restore', () {
    test('fusionne le profil local avec /auth/me et privilégie le serveur',
        () async {
      final token = fakeJwt(
        expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
      );
      final store = MemorySessionStore(
        token: token,
        profile: <String, dynamic>{
          'display_name': 'Nom Local',
          'email': 'local@example.test',
          'agency_name': 'Agence Locale',
          'role': 'AGENT',
          'permissions': <String>['stale:permission'],
        },
      );
      final repository = memoryRepository(
        MockClient((request) async {
          expect(request.url.path, '/api/v1/auth/me');
          expect(request.headers['authorization'], 'Bearer $token');
          return jsonResponse(<String, dynamic>{
            'user_id': 'user-server',
            'agency_id': 'agency-server',
            'role': 'DIRECTOR',
            'permissions': <String>['crm:read', 'team:manage'],
          });
        }),
        store: store,
      );

      final session = await repository.restore();

      expect(session, isNotNull);
      expect(session!.displayName, 'Nom Local');
      expect(session.email, 'local@example.test');
      expect(session.agencyName, 'Agence Locale');
      expect(session.userId, 'user-server');
      expect(session.role, 'DIRECTOR');
      expect(session.permissions, <String>['crm:read', 'team:manage']);
      expect(session.offline, isFalse);
    });

    test('efface la session sur 401 sans profil de secours', () async {
      final store = MemorySessionStore(
        token: fakeJwt(
          expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
        ),
        profile: <String, dynamic>{'display_name': 'Local'},
      );
      final repository = memoryRepository(
        MockClient(
            (request) async => http.Response('{"detail":"expired"}', 401)),
        store: store,
      );

      expect(await repository.restore(), isNull);
      expect(await store.readToken(), isNull);
      expect(await store.readProfile(), isNull);
    });

    test('retourne une session hors ligne si le réseau échoue', () async {
      final token = fakeJwt(
        expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
      );
      final store = MemorySessionStore(
        token: token,
        profile: <String, dynamic>{
          'display_name': 'Profil Local',
          'role': 'AGENT',
          'permissions': <String>['crm:read'],
        },
      );
      final repository = memoryRepository(
        MockClient((request) async => throw http.ClientException('offline')),
        store: store,
      );

      final session = await repository.restore();

      expect(session, isNotNull);
      expect(session!.offline, isTrue);
      expect(session.displayName, 'Profil Local');
      expect(session.accessToken, token);
    });

    test('efface la session sur 403 explicite', () async {
      final store = MemorySessionStore(
        token: fakeJwt(
          expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
        ),
        profile: <String, dynamic>{'display_name': 'Local'},
      );
      final repository = memoryRepository(
        MockClient((request) async =>
            http.Response('{"detail":"Compte désactivé"}', 403)),
        store: store,
      );

      expect(await repository.restore(), isNull);
      expect(await store.readToken(), isNull);
    });

    test('conserve la session hors ligne sur erreur serveur 500', () async {
      final token = fakeJwt(
        expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
      );
      final store = MemorySessionStore(
        token: token,
        profile: <String, dynamic>{
          'display_name': 'Profil Local',
          'role': 'AGENT',
          'permissions': <String>['crm:read'],
        },
      );
      final repository = memoryRepository(
        MockClient((request) async => http.Response('{"detail":"boom"}', 500)),
        store: store,
      );

      final session = await repository.restore();

      expect(session, isNotNull);
      expect(session!.offline, isTrue);
      expect(session.displayName, 'Profil Local');
      expect(await store.readToken(), token);
    });

    test('conserve la session hors ligne sur timeout', () async {
      final token = fakeJwt(
        expiresAt: DateTime.now().toUtc().add(const Duration(hours: 1)),
      );
      final store = MemorySessionStore(
        token: token,
        profile: <String, dynamic>{
          'display_name': 'Profil Local',
          'role': 'AGENT',
        },
      );
      final api = ApiClient(
        baseUrl: 'https://api.example.test',
        timeout: const Duration(milliseconds: 5),
        retries: 0,
        client: MockClient((request) async {
          await Future<void>.delayed(const Duration(milliseconds: 50));
          return jsonResponse(<String, dynamic>{});
        }),
      );
      final repository = SessionRepository(api: api, store: store);

      final session = await repository.restore();

      expect(session?.offline, isTrue);
      expect(session?.displayName, 'Profil Local');
    });

    test('accepte un jeton valide proche de son expiration', () async {
      final token = fakeJwt(
        expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 1)),
      );
      final store = MemorySessionStore(
        token: token,
        profile: <String, dynamic>{'display_name': 'Profil Local'},
      );
      final repository = memoryRepository(
        MockClient((request) async => jsonResponse(<String, dynamic>{
              'user_id': 'u1',
              'role': 'AGENT',
              'permissions': <String>['crm:read'],
            })),
        store: store,
      );

      final session = await repository.restore();

      expect(session, isNotNull);
      expect(session!.offline, isFalse);
      expect(session.isExpired, isFalse);
      expect(session.expiresAt, isNotNull);
    });

    test('efface un jeton expiré sans appeler le serveur', () async {
      var calls = 0;
      final store = MemorySessionStore(
        token: fakeJwt(
          expiresAt:
              DateTime.now().toUtc().subtract(const Duration(minutes: 1)),
        ),
        profile: <String, dynamic>{'display_name': 'Local'},
      );
      final repository = memoryRepository(
        MockClient((request) async {
          calls++;
          return jsonResponse(<String, dynamic>{});
        }),
        store: store,
      );

      expect(await repository.restore(), isNull);
      expect(calls, 0);
      expect(await store.readToken(), isNull);
    });
  });

  group('registration', () {
    test('registerAgency crée une session persistée', () async {
      final payload = sessionPayload(
        role: 'DIRECTOR',
        permissions: agencyPermissions,
        displayName: 'Directrice',
      );
      final store = MemorySessionStore();
      final repository = memoryRepository(
        MockClient((request) async {
          expect(request.url.path, '/api/v1/auth/register');
          expect(jsonDecode(request.body)['agency_name'], 'Agence Test');
          return jsonResponse(payload, 201);
        }),
        store: store,
      );

      final session = await repository.registerAgency(
        agencyName: 'Agence Test',
        email: 'director@example.test',
        password: 'password-123',
        displayName: 'Directrice',
      );

      expect(session.role, 'DIRECTOR');
      expect(await store.readToken(), payload['access_token']);
    });

    test('registerClient cible le bon endpoint', () async {
      final repository = memoryRepository(
        MockClient((request) async {
          expect(request.url.path, '/api/v1/auth/register-client');
          expect(jsonDecode(request.body)['role'], 'SELLER');
          return jsonResponse(sessionPayload(role: 'SELLER'), 201);
        }),
      );

      final session = await repository.registerClient(
        email: 'seller@example.test',
        password: 'password-123',
        displayName: 'Vendeur',
        role: 'SELLER',
        countryCode: 'FR',
      );
      expect(session.role, 'SELLER');
    });
  });

  group('expiry', () {
    test('signOut efface jeton et profil', () async {
      final store = MemorySessionStore();
      final repository = memoryRepository(
        MockClient((request) async => jsonResponse(sessionPayload())),
        store: store,
      );
      await repository.signIn('a@example.test', 'password-123');

      await repository.signOut();

      expect(await store.readToken(), isNull);
      expect(await store.readProfile(), isNull);
      expect(repository.api.accessToken, isNull);
    });

    test('un 401 authentifié notifie la couche session et efface le jeton',
        () async {
      final store = MemorySessionStore();
      final repository = memoryRepository(
        MockClient((request) async {
          if (request.url.path == '/api/v1/auth/login') {
            return jsonResponse(sessionPayload());
          }
          return http.Response('{"detail":"expired"}', 401);
        }),
        store: store,
      );
      await repository.signIn('a@example.test', 'password-123');
      var expired = 0;
      repository.onSessionExpired = () => expired++;

      await expectLater(
        repository.api.getJson('/api/v1/crm/contacts'),
        throwsA(isA<ApiException>()),
      );
      await Future<void>.delayed(Duration.zero);

      expect(expired, 1);
      expect(await store.readToken(), isNull);
    });

    test('parseJwtExpiry lit exp et reste tolérant aux jetons invalides', () {
      final expiry = DateTime.utc(2030, 1, 2, 3, 4, 5);
      expect(parseJwtExpiry(fakeJwt(expiresAt: expiry)), expiry);
      expect(parseJwtExpiry('not-a-jwt'), isNull);
      expect(parseJwtExpiry(fakeJwt()), isNull);
    });

    test('les libellés de rôle sont en français', () {
      expect(const Session(accessToken: 'x', role: 'DIRECTOR').roleLabel,
          'Directeur d’agence');
      expect(const Session(accessToken: 'x', role: 'BUYER').roleLabel,
          'Acquéreur');
      expect(
          const Session(accessToken: 'x', role: 'UNKNOWN').roleLabel, 'Compte');
    });
  });

  group('controller refresh', () {
    test('rafraîchit sans repasser par l’écran de démarrage', () async {
      final controller = SessionController(
        repository: memoryRepository(MockClient((request) async {
          if (request.url.path == '/api/v1/auth/login') {
            return jsonResponse(sessionPayload());
          }
          if (request.url.path == '/api/v1/auth/me') {
            return jsonResponse(<String, dynamic>{
              'user_id': 'user-test',
              'agency_id': 'agency-test',
              'role': 'DIRECTOR',
              'permissions': <String>['crm:read', 'team:manage'],
            });
          }
          return http.Response('{}', 404);
        })),
      );
      addTearDown(controller.dispose);
      await controller.signIn('agent@example.test', 'password-123');
      final statuses = <SessionStatus>[];
      controller.addListener(() => statuses.add(controller.status));

      await controller.refresh();

      expect(statuses, isNot(contains(SessionStatus.initializing)));
      expect(controller.isAuthenticated, isTrue);
      expect(controller.session?.role, 'DIRECTOR');
      expect(controller.session?.permissions, contains('team:manage'));
    });

    test('conserve la session hors ligne si le serveur tombe', () async {
      final controller = SessionController(
        repository: memoryRepository(
          MockClient((request) async {
            if (request.url.path == '/api/v1/auth/login') {
              return jsonResponse(sessionPayload());
            }
            return http.Response('{"detail":"boom"}', 500);
          }),
        ),
      );
      addTearDown(controller.dispose);
      await controller.signIn('agent@example.test', 'password-123');

      await controller.refresh();

      expect(controller.isAuthenticated, isTrue);
      expect(controller.isOffline, isTrue);
      expect(controller.session?.displayName, 'Alex Agent');
    });

    test('déconnecte si le jeton n’est plus valide', () async {
      var calls = 0;
      final controller = SessionController(
        repository: memoryRepository(MockClient((request) async {
          calls++;
          if (request.url.path == '/api/v1/auth/login') {
            return jsonResponse(sessionPayload());
          }
          return http.Response('{"detail":"expired"}', 401);
        })),
      );
      addTearDown(controller.dispose);
      await controller.signIn('agent@example.test', 'password-123');

      await controller.refresh();

      expect(controller.isAuthenticated, isFalse);
      expect(controller.error, contains('expiré'));
      expect(calls, 2);
    });
  });
}
