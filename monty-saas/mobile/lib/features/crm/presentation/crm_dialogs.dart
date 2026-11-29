import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../core/formatting/formatters.dart';
import '../domain/crm_api_models.dart';

class ContactDraft {
  const ContactDraft({
    required this.fullName,
    required this.email,
    required this.phone,
    required this.city,
    required this.budgetEuro,
    required this.role,
    required this.consentGranted,
    required this.countryCode,
  });

  final String fullName;
  final String email;
  final String phone;
  final String city;
  final int budgetEuro;
  final CrmRole role;
  final bool consentGranted;
  final String countryCode;
}

class ExchangeDraft {
  const ExchangeDraft(this.channel, this.summary);

  final ExchangeChannel channel;
  final String summary;
}

Future<ContactDraft?> showNewContactDialog(BuildContext context) =>
    showDialog<ContactDraft>(
      context: context,
      builder: (_) => const _NewContactDialog(),
    );

Future<ExchangeDraft?> showExchangeDialog(
  BuildContext context,
  CrmContact contact,
) =>
    showDialog<ExchangeDraft>(
      context: context,
      builder: (_) => _ExchangeDialog(contact: contact),
    );

Future<String?> showNoteDialog(
  BuildContext context,
  CrmContact contact,
) =>
    showDialog<String>(
      context: context,
      builder: (_) => _NoteDialog(contact: contact),
    );

class _NewContactDialog extends StatefulWidget {
  const _NewContactDialog();

  @override
  State<_NewContactDialog> createState() => _NewContactDialogState();
}

class _NewContactDialogState extends State<_NewContactDialog> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _city = TextEditingController();
  final _budget = TextEditingController();
  CrmRole _role = CrmRole.lead;
  String _country = 'FR';
  bool _consent = true;

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _phone.dispose();
    _city.dispose();
    _budget.dispose();
    super.dispose();
  }

  int get _budgetValue {
    final digits = _budget.text.replaceAll(RegExp(r'[^0-9]'), '');
    final value = int.tryParse(digits) ?? 0;
    return value.clamp(0, 50000000);
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    Navigator.pop(
      context,
      ContactDraft(
        fullName: _name.text.trim(),
        email: _email.text.trim(),
        phone: _phone.text.trim(),
        city: _city.text.trim(),
        budgetEuro: _budgetValue,
        role: _role,
        consentGranted: _consent,
        countryCode: _country,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return AlertDialog(
      title: const Text('Créer un contact'),
      insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
      content: SizedBox(
        width: 520,
        child: SingleChildScrollView(
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                TextFormField(
                  controller: _name,
                  autofocus: true,
                  textCapitalization: TextCapitalization.words,
                  textInputAction: TextInputAction.next,
                  decoration: const InputDecoration(
                    labelText: 'Nom complet *',
                    prefixIcon: Icon(Icons.person_outline),
                  ),
                  validator: (value) => (value?.trim().length ?? 0) < 2
                      ? 'Nom obligatoire (2 caractères minimum).'
                      : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _email,
                  keyboardType: TextInputType.emailAddress,
                  textInputAction: TextInputAction.next,
                  decoration: const InputDecoration(
                    labelText: 'E-mail',
                    prefixIcon: Icon(Icons.mail_outline),
                  ),
                  validator: (value) {
                    final email = value?.trim() ?? '';
                    if (email.isEmpty) return null;
                    if (!email.contains('@') || email.contains(' ')) {
                      return 'Adresse e-mail invalide.';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _phone,
                  keyboardType: TextInputType.phone,
                  textInputAction: TextInputAction.next,
                  inputFormatters: <TextInputFormatter>[
                    FilteringTextInputFormatter.allow(RegExp(r'[0-9+ .()-]')),
                  ],
                  decoration: const InputDecoration(
                    labelText: 'Téléphone',
                    prefixIcon: Icon(Icons.phone_outlined),
                  ),
                  validator: (value) {
                    final phone = value?.trim() ?? '';
                    if (phone.isEmpty) return null;
                    final digits = phone.replaceAll(RegExp(r'[^0-9]'), '');
                    return digits.length < 6 ? 'Numéro invalide.' : null;
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _city,
                  textCapitalization: TextCapitalization.words,
                  textInputAction: TextInputAction.next,
                  decoration: const InputDecoration(
                    labelText: 'Ville / secteur',
                    prefixIcon: Icon(Icons.location_city_outlined),
                  ),
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _budget,
                  keyboardType: TextInputType.number,
                  textInputAction: TextInputAction.done,
                  inputFormatters: <TextInputFormatter>[
                    FilteringTextInputFormatter.digitsOnly,
                  ],
                  decoration: const InputDecoration(
                    labelText: 'Budget (€)',
                    prefixIcon: Icon(Icons.euro_outlined),
                    helperText: 'Facultatif, plafonné à 50 000 000 €',
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Expanded(
                      child: DropdownButtonFormField<CrmRole>(
                        initialValue: _role,
                        decoration: const InputDecoration(
                          labelText: 'Type de contact',
                        ),
                        items: CrmRole.values
                            .map((role) => DropdownMenuItem<CrmRole>(
                                  value: role,
                                  child: Text(role.label),
                                ))
                            .toList(),
                        onChanged: (value) {
                          if (value != null) setState(() => _role = value);
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _country,
                        decoration: const InputDecoration(labelText: 'Pays'),
                        items: const <DropdownMenuItem<String>>[
                          DropdownMenuItem(value: 'FR', child: Text('France')),
                          DropdownMenuItem(
                              value: 'PT', child: Text('Portugal')),
                        ],
                        onChanged: (value) {
                          if (value != null) setState(() => _country = value);
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  value: _consent,
                  onChanged: (value) => setState(() => _consent = value),
                  title: const Text('Consentement RGPD explicite'),
                  subtitle: Text(
                    'Requis pour la prospection. Décochez uniquement pour un '
                    'contact entrant légitime.',
                    style: theme.textTheme.bodySmall,
                  ),
                ),
                if (_budgetValue > 0)
                  Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Budget enregistré : ${formatEuro(_budgetValue)}',
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
      actions: <Widget>[
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Annuler'),
        ),
        FilledButton(
          onPressed: _submit,
          child: const Text('Créer'),
        ),
      ],
    );
  }
}

class _ExchangeDialog extends StatefulWidget {
  const _ExchangeDialog({required this.contact});

  final CrmContact contact;

  @override
  State<_ExchangeDialog> createState() => _ExchangeDialogState();
}

class _ExchangeDialogState extends State<_ExchangeDialog> {
  final _formKey = GlobalKey<FormState>();
  final _summary = TextEditingController();
  ExchangeChannel _channel = ExchangeChannel.call;

  @override
  void dispose() {
    _summary.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    Navigator.pop(context, ExchangeDraft(_channel, _summary.text.trim()));
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
        title: Text('Nouvel échange — ${widget.contact.fullName}'),
        insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
        content: SizedBox(
          width: 520,
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                DropdownButtonFormField<ExchangeChannel>(
                  initialValue: _channel,
                  decoration: const InputDecoration(labelText: 'Canal'),
                  items: ExchangeChannel.values
                      .map((channel) => DropdownMenuItem<ExchangeChannel>(
                            value: channel,
                            child: Text(channel.label),
                          ))
                      .toList(),
                  onChanged: (value) {
                    if (value != null) setState(() => _channel = value);
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _summary,
                  autofocus: true,
                  maxLines: 4,
                  maxLength: 1500,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(
                    labelText: 'Compte rendu *',
                    hintText: 'Résumé de l’appel, visite ou rendez-vous',
                  ),
                  validator: (value) => (value?.trim().length ?? 0) < 2
                      ? 'Compte rendu obligatoire (2 caractères minimum).'
                      : null,
                ),
              ],
            ),
          ),
        ),
        actions: <Widget>[
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Annuler'),
          ),
          FilledButton(onPressed: _submit, child: const Text('Enregistrer')),
        ],
      );
}

class _NoteDialog extends StatefulWidget {
  const _NoteDialog({required this.contact});

  final CrmContact contact;

  @override
  State<_NoteDialog> createState() => _NoteDialogState();
}

class _NoteDialogState extends State<_NoteDialog> {
  final _formKey = GlobalKey<FormState>();
  final _content = TextEditingController();

  @override
  void dispose() {
    _content.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    Navigator.pop(context, _content.text.trim());
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
        title: Text('Note privée — ${widget.contact.fullName}'),
        insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
        content: SizedBox(
          width: 520,
          child: Form(
            key: _formKey,
            child: TextFormField(
              controller: _content,
              autofocus: true,
              maxLines: 5,
              maxLength: 2000,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(
                labelText: 'Contenu de la note *',
                helperText: 'Visible uniquement par les rôles autorisés.',
              ),
              validator: (value) => (value?.trim().length ?? 0) < 2
                  ? 'Note obligatoire (2 caractères minimum).'
                  : null,
            ),
          ),
        ),
        actions: <Widget>[
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Annuler'),
          ),
          FilledButton(onPressed: _submit, child: const Text('Enregistrer')),
        ],
      );
}
