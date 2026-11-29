import '../../../core/network/api_client.dart';
import '../domain/crm_api_models.dart';

class CrmRepository {
  const CrmRepository(this.api);

  final ApiClient api;

  Future<List<CrmContact>> contacts({
    String query = '',
    CrmRole? role,
  }) async {
    final parameters = <String, String>{
      if (query.trim().isNotEmpty) 'query': query.trim(),
      if (role != null) 'role': role.code,
    };
    final result = await api.getJson(
      '/api/v1/crm/contacts',
      query: parameters.isEmpty ? null : parameters,
    );
    final rows = result['contacts'];
    if (rows is! List) {
      throw const ApiException(
        'Liste des contacts invalide.',
        kind: ApiErrorKind.decoding,
      );
    }
    return rows
        .whereType<Map<String, dynamic>>()
        .map(CrmContact.fromJson)
        .toList(growable: false);
  }

  /// The backend exposes no single-contact endpoint, so deep links resolve the
  /// contact through the tenant-scoped list.
  Future<CrmContact?> contactById(String id) async {
    final all = await contacts();
    for (final contact in all) {
      if (contact.id == id) return contact;
    }
    return null;
  }

  Future<CrmContact> createContact({
    required String fullName,
    String email = '',
    String phone = '',
    String city = '',
    int budgetEuro = 0,
    String role = 'LEAD',
    bool consentGranted = true,
    String countryCode = 'FR',
    String legalBasis = 'Consentement explicite (Art. 6.1.a)',
  }) async {
    final result = await api.postJson('/api/v1/crm/contacts', body: {
      'full_name': fullName.trim(),
      'email': email.trim(),
      'phone': phone.trim(),
      'city': city.trim(),
      'budget_euro': budgetEuro,
      'role': role,
      'country_code': countryCode,
      'consent_granted': consentGranted,
      'legal_basis': legalBasis,
    });
    return CrmContact.fromJson(result);
  }

  Future<void> addExchange(
    String contactId,
    String summary, {
    ExchangeChannel channel = ExchangeChannel.call,
  }) async {
    await api.postJson(
      '/api/v1/crm/contacts/$contactId/exchanges',
      body: {'channel': channel.code, 'summary': summary.trim()},
    );
  }

  Future<List<CrmPrivateNote>> privateNotes(String contactId) async {
    final result =
        await api.getJson('/api/v1/crm/contacts/$contactId/private-notes');
    final rows = result['notes'];
    if (rows is! List) {
      throw const ApiException(
        'Liste des notes privées invalide.',
        kind: ApiErrorKind.decoding,
      );
    }
    return rows
        .whereType<Map<String, dynamic>>()
        .map(CrmPrivateNote.fromJson)
        .toList(growable: false);
  }

  Future<CrmPrivateNote> addPrivateNote(
    String contactId,
    String content,
  ) async {
    final result = await api.postJson(
      '/api/v1/crm/contacts/$contactId/private-notes',
      body: {'content': content.trim()},
    );
    return CrmPrivateNote.fromJson(result);
  }

  Future<List<CrmFollowUp>> automaticFollowUps() async {
    final result = await api.getJson('/api/v1/crm/followups/auto');
    final rows = result['tasks'];
    if (rows is! List) {
      throw const ApiException(
        'Liste des relances invalide.',
        kind: ApiErrorKind.decoding,
      );
    }
    return rows
        .whereType<Map<String, dynamic>>()
        .map(CrmFollowUp.fromJson)
        .toList(growable: false);
  }

  Future<void> completeFollowUp(String id) async {
    await api.postJson('/api/v1/crm/followups/$id/complete');
  }
}
