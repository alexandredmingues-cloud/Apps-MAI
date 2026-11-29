abstract final class AppRoutes {
  static const String splash = '/splash';
  static const String login = '/login';
  static const String register = '/register';
  static const String home = '/home';
  static const String crm = '/crm';
  static const String contactPrefix = '/crm/contact';

  static String contact(String id) =>
      '$contactPrefix/${Uri.encodeComponent(id)}';

  /// Extracts the contact id from `/crm/contact/<id>` or `?id=<id>`.
  static String? contactId(String location) {
    final uri = Uri.parse(location);
    final segments = uri.pathSegments;
    if (segments.length >= 3 &&
        segments[0] == 'crm' &&
        segments[1] == 'contact') {
      return Uri.decodeComponent(segments[2]);
    }
    final queryId = uri.queryParameters['id'];
    return (queryId == null || queryId.isEmpty) ? null : queryId;
  }

  /// Maps any incoming path to a known location. Unknown paths fall back to
  /// the home route so the auth guard can decide what to display.
  static String normalize(String path, [Map<String, String> query = const {}]) {
    if (path.isEmpty || path == '/') return home;
    if (path == login || path == register || path == crm || path == home) {
      return path;
    }
    if (path == contactPrefix || path.startsWith('$contactPrefix/')) {
      final id = contactId(path) ?? query['id'];
      if (id == null || id.isEmpty) return crm;
      return contact(id);
    }
    return home;
  }
}
