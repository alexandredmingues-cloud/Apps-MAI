/// Runtime configuration injected at build time.
///
/// `API_BASE_URL` is provided with `--dart-define=API_BASE_URL=https://...`.
/// Keeping the default empty makes an unconfigured build fail loudly in the UI
/// instead of silently calling a local server that will not exist on device.
abstract final class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment('API_BASE_URL');
  static const String environment = String.fromEnvironment(
    'APP_ENV',
    defaultValue: 'production',
  );

  static bool get isApiConfigured => apiBaseUrl.trim().isNotEmpty;

  static String get effectiveApiBaseUrl =>
      isApiConfigured ? apiBaseUrl.trim() : 'http://localhost:8000';
}
