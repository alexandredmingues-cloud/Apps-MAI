import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mon_agent_mobile/app/app_router.dart';
import 'package:mon_agent_mobile/app/app_routes.dart';
import 'package:mon_agent_mobile/features/auth/application/session_controller.dart';
import 'package:mon_agent_mobile/features/auth/data/session_store.dart';

import '../support/test_helpers.dart';

void main() {
  test('le routeur redirige un visiteur vers /login puis rejoue le lien',
      () async {
    final controller = SessionController(
      repository: memoryRepository(
        MockClient((request) async {
          if (request.url.path == '/api/v1/auth/login') {
            return jsonResponse(sessionPayload());
          }
          return http.Response('{}', 200);
        }),
        store: MemorySessionStore(),
      ),
    );
    addTearDown(controller.dispose);
    await controller.restore();

    final router = AppRouterDelegate(session: controller, apiConfigured: true);
    addTearDown(router.dispose);

    await router.setNewRoutePath(
      const AppRouteConfiguration('/crm/contact/c-9'),
    );
    expect(router.currentConfiguration.location, AppRoutes.login);

    await controller.signIn('agent@example.test', 'password-123');
    expect(router.currentConfiguration.location, '/crm/contact/c-9');
  });
}

