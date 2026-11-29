import 'package:flutter_test/flutter_test.dart';
import 'package:mon_agent_mobile/app/app_router.dart';
import 'package:mon_agent_mobile/app/app_routes.dart';

void main() {
  group('AppRoutes.normalize', () {
    test('maps known paths and the root to the expected location', () {
      expect(AppRoutes.normalize('/'), AppRoutes.home);
      expect(AppRoutes.normalize(''), AppRoutes.home);
      expect(AppRoutes.normalize('/login'), AppRoutes.login);
      expect(AppRoutes.normalize('/register'), AppRoutes.register);
      expect(AppRoutes.normalize('/crm'), AppRoutes.crm);
      expect(AppRoutes.normalize('/home'), AppRoutes.home);
    });

    test('maps contact deep links and keeps the id', () {
      expect(AppRoutes.normalize('/crm/contact/c-1'), '/crm/contact/c-1');
      expect(AppRoutes.normalize('/crm/contact', {'id': 'c-2'}),
          '/crm/contact/c-2');
      expect(AppRoutes.normalize('/crm/contact'), AppRoutes.crm);
      expect(AppRoutes.normalize('/crm/contact/abc/def'), '/crm/contact/abc');
    });

    test('falls back to home for unknown paths', () {
      expect(AppRoutes.normalize('/nothing/here'), AppRoutes.home);
    });

    test('encodes and decodes contact ids safely', () {
      final location = AppRoutes.contact('id/with space');
      expect(location, '/crm/contact/id%2Fwith%20space');
      expect(AppRoutes.contactId(location), 'id/with space');
      expect(AppRoutes.contactId('/crm/contact?id=c-3'), 'c-3');
      expect(AppRoutes.contactId('/crm'), isNull);
    });
  });

  test('AppRouteConfiguration compares by location', () {
    expect(const AppRouteConfiguration('/crm'),
        const AppRouteConfiguration('/crm'));
    expect(const AppRouteConfiguration('/crm').hashCode,
        const AppRouteConfiguration('/crm').hashCode);
    expect(const AppRouteConfiguration('/crm'),
        isNot(const AppRouteConfiguration('/home')));
  });
}
