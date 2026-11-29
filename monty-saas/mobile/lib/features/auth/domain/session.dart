import 'dart:convert';

/// Authenticated session held in memory and mirrored in secure storage.
class Session {
  const Session({
    required this.accessToken,
    this.tokenType = 'bearer',
    this.userId = '',
    this.agencyId = '',
    this.agencyName = '',
    this.displayName = '',
    this.email = '',
    this.role = '',
    this.permissions = const <String>[],
    this.expiresAt,
    this.offline = false,
  });

  final String accessToken;
  final String tokenType;
  final String userId;
  final String agencyId;
  final String agencyName;
  final String displayName;
  final String email;
  final String role;
  final List<String> permissions;
  final DateTime? expiresAt;

  /// True when the profile was restored from local storage because the
  /// backend was unreachable during the last validation attempt.
  final bool offline;

  factory Session.fromJson(Map<String, dynamic> json) => Session(
        accessToken: json['access_token'] as String? ?? '',
        tokenType: json['token_type'] as String? ?? 'bearer',
        userId: json['user_id'] as String? ?? '',
        agencyId: json['agency_id'] as String? ?? '',
        agencyName: json['agency_name'] as String? ?? '',
        displayName: json['display_name'] as String? ?? '',
        email: json['email'] as String? ?? '',
        role: json['role'] as String? ?? '',
        permissions: (json['permissions'] as List?)
                ?.whereType<String>()
                .toList(growable: false) ??
            const <String>[],
        expiresAt: parseJwtExpiry(json['access_token'] as String? ?? ''),
        offline: json['offline'] as bool? ?? false,
      );

  /// Serialized without the bearer token: tokens live in their own secure
  /// storage entry so a profile read never exposes credentials.
  Map<String, dynamic> toProfileJson() => <String, dynamic>{
        'token_type': tokenType,
        'user_id': userId,
        'agency_id': agencyId,
        'agency_name': agencyName,
        'display_name': displayName,
        'email': email,
        'role': role,
        'permissions': permissions,
        'offline': offline,
      };

  String get effectiveDisplayName {
    if (displayName.trim().isNotEmpty) return displayName.trim();
    if (email.trim().isNotEmpty) return email.trim();
    return 'Utilisateur';
  }

  bool hasPermission(String permission) => permissions.contains(permission);

  bool get isExpired {
    final expiry = expiresAt;
    return expiry != null && DateTime.now().toUtc().isAfter(expiry);
  }

  String get roleLabel => switch (role) {
        'SUPER_ADMIN' => 'Super administrateur',
        'DIRECTOR' => 'Directeur d’agence',
        'ADMIN' => 'Administrateur',
        'AGENT' => 'Agent immobilier',
        'ASSISTANT' => 'Assistant',
        'BUYER' => 'Acquéreur',
        'SELLER' => 'Vendeur',
        _ => 'Compte',
      };

  Session copyWith({
    String? accessToken,
    String? agencyName,
    String? displayName,
    String? email,
    String? role,
    List<String>? permissions,
    DateTime? expiresAt,
    bool? offline,
  }) =>
      Session(
        accessToken: accessToken ?? this.accessToken,
        tokenType: tokenType,
        userId: userId,
        agencyId: agencyId,
        agencyName: agencyName ?? this.agencyName,
        displayName: displayName ?? this.displayName,
        email: email ?? this.email,
        role: role ?? this.role,
        permissions: permissions ?? this.permissions,
        expiresAt: expiresAt ?? this.expiresAt,
        offline: offline ?? this.offline,
      );
}

/// Decodes the `exp` claim of a JWT without verifying its signature.
/// Used only for proactive client-side expiry detection; the server keeps
/// enforcing token validity.
DateTime? parseJwtExpiry(String token) {
  final parts = token.split('.');
  if (parts.length != 3) return null;
  try {
    final payload = utf8.decode(
      base64Url.decode(base64Url.normalize(parts[1])),
    );
    final decoded = jsonDecode(payload);
    if (decoded is! Map<String, dynamic>) return null;
    final exp = decoded['exp'];
    if (exp is int) {
      return DateTime.fromMillisecondsSinceEpoch(exp * 1000, isUtc: true);
    }
    if (exp is double) {
      return DateTime.fromMillisecondsSinceEpoch(exp.toInt() * 1000, isUtc: true);
    }
  } on FormatException {
    return null;
  } on ArgumentError {
    return null;
  }
  return null;
}
