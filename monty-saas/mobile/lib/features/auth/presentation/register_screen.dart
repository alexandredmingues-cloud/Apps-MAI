import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../application/session_controller.dart';

enum RegisterMode { agency, client }

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({
    required this.session,
    this.onLogin,
    super.key,
  });

  final SessionController session;
  final VoidCallback? onLogin;

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _agencyName = TextEditingController();
  final _displayName = TextEditingController();
  final _email = TextEditingController();
  final _city = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  RegisterMode _mode = RegisterMode.agency;
  String _country = 'FR';
  String _clientRole = 'BUYER';
  bool _obscure = true;

  @override
  void dispose() {
    _agencyName.dispose();
    _displayName.dispose();
    _email.dispose();
    _city.dispose();
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    FocusScope.of(context).unfocus();
    if (_mode == RegisterMode.agency) {
      await widget.session.registerAgency(
        agencyName: _agencyName.text,
        email: _email.text,
        password: _password.text,
        displayName: _displayName.text,
        city: _city.text,
        countryCode: _country,
      );
    } else {
      await widget.session.registerClient(
        email: _email.text,
        password: _password.text,
        displayName: _displayName.text,
        role: _clientRole,
        countryCode: _country,
      );
    }
  }

  String? _validatePassword(String? value) {
    final password = value ?? '';
    if (password.length < 8) return '8 caractères minimum.';
    if (password.length > 128) return '128 caractères maximum.';
    return null;
  }

  Widget _countryField(bool busy) => DropdownButtonFormField<String>(
        initialValue: _country,
        isExpanded: true,
        decoration: const InputDecoration(labelText: 'Pays'),
        items: const <DropdownMenuItem<String>>[
          DropdownMenuItem(value: 'FR', child: Text('France')),
          DropdownMenuItem(value: 'PT', child: Text('Portugal')),
        ],
        onChanged: busy
            ? null
            : (value) {
                if (value != null) setState(() => _country = value);
              },
      );

  Widget _clientRoleField(bool busy) => DropdownButtonFormField<String>(
        initialValue: _clientRole,
        isExpanded: true,
        decoration: const InputDecoration(labelText: 'Profil'),
        items: const <DropdownMenuItem<String>>[
          DropdownMenuItem(value: 'BUYER', child: Text('Acquéreur')),
          DropdownMenuItem(value: 'SELLER', child: Text('Vendeur')),
        ],
        onChanged: busy
            ? null
            : (value) {
                if (value != null) setState(() => _clientRole = value);
              },
      );

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final busy = widget.session.isBusy;
    final error = widget.session.error;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Créer un compte', overflow: TextOverflow.ellipsis),
        leading: widget.onLogin == null
            ? null
            : IconButton(
                tooltip: 'Retour à la connexion',
                onPressed: busy ? null : widget.onLogin,
                icon: const Icon(Icons.arrow_back),
              ),
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: AutofillGroup(
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      Semantics(
                        header: true,
                        child: Text(
                          'Rejoindre MON-AGENT',
                          style: theme.textTheme.headlineSmall
                              ?.copyWith(color: brandColor),
                        ),
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'Choisissez le profil adapté. Les autorisations sont '
                        'appliquées côté serveur après création.',
                      ),
                      const SizedBox(height: 16),
                      SingleChildScrollView(
                        scrollDirection: Axis.horizontal,
                        child: SegmentedButton<RegisterMode>(
                          showSelectedIcon: false,
                          segments: const <ButtonSegment<RegisterMode>>[
                            ButtonSegment<RegisterMode>(
                              value: RegisterMode.agency,
                              icon: Icon(Icons.business_outlined),
                              label: Text('Agence'),
                            ),
                            ButtonSegment<RegisterMode>(
                              value: RegisterMode.client,
                              icon: Icon(Icons.person_outline),
                              label: Text('Client'),
                            ),
                          ],
                          selected: <RegisterMode>{_mode},
                          onSelectionChanged: busy
                              ? null
                              : (selection) =>
                                  setState(() => _mode = selection.first),
                        ),
                      ),
                      const SizedBox(height: 16),
                      if (_mode == RegisterMode.agency) ...<Widget>[
                        TextFormField(
                          controller: _agencyName,
                          textCapitalization: TextCapitalization.words,
                          textInputAction: TextInputAction.next,
                          decoration: const InputDecoration(
                            labelText: 'Nom de l’agence *',
                            prefixIcon: Icon(Icons.apartment_outlined),
                          ),
                          validator: (value) => (value?.trim().length ?? 0) < 2
                              ? 'Nom d’agence obligatoire.'
                              : null,
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _city,
                          textCapitalization: TextCapitalization.words,
                          textInputAction: TextInputAction.next,
                          decoration: const InputDecoration(
                            labelText: 'Ville',
                            prefixIcon: Icon(Icons.location_city_outlined),
                          ),
                        ),
                        const SizedBox(height: 12),
                      ],
                      TextFormField(
                        controller: _displayName,
                        textCapitalization: TextCapitalization.words,
                        textInputAction: TextInputAction.next,
                        autofillHints: const <String>[AutofillHints.name],
                        decoration: const InputDecoration(
                          labelText: 'Nom affiché *',
                          prefixIcon: Icon(Icons.badge_outlined),
                        ),
                        validator: (value) => (value?.trim().length ?? 0) < 2
                            ? 'Nom affiché obligatoire.'
                            : null,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        textInputAction: TextInputAction.next,
                        autofillHints: const <String>[
                          AutofillHints.email,
                          AutofillHints.newUsername,
                        ],
                        decoration: const InputDecoration(
                          labelText: 'Adresse e-mail *',
                          prefixIcon: Icon(Icons.mail_outline),
                        ),
                        validator: (value) {
                          final email = value?.trim() ?? '';
                          if (email.length < 5 || !email.contains('@')) {
                            return 'Adresse e-mail invalide.';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 12),
                      LayoutBuilder(
                        builder: (context, constraints) {
                          final country = _countryField(busy);
                          final role = _mode == RegisterMode.client
                              ? _clientRoleField(busy)
                              : null;
                          if (role == null || constraints.maxWidth < 420) {
                            return Column(
                              children: <Widget>[
                                country,
                                if (role != null) ...<Widget>[
                                  const SizedBox(height: 12),
                                  role,
                                ],
                              ],
                            );
                          }
                          return Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: <Widget>[
                              Expanded(child: country),
                              const SizedBox(width: 12),
                              Expanded(child: role),
                            ],
                          );
                        },
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _password,
                        obscureText: _obscure,
                        textInputAction: TextInputAction.next,
                        autofillHints: const <String>[
                          AutofillHints.newPassword,
                        ],
                        decoration: InputDecoration(
                          labelText: 'Mot de passe *',
                          prefixIcon: const Icon(Icons.lock_outline),
                          suffixIcon: IconButton(
                            tooltip: _obscure
                                ? 'Afficher le mot de passe'
                                : 'Masquer le mot de passe',
                            onPressed: () =>
                                setState(() => _obscure = !_obscure),
                            icon: Icon(_obscure
                                ? Icons.visibility_outlined
                                : Icons.visibility_off_outlined),
                          ),
                        ),
                        validator: _validatePassword,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _confirm,
                        obscureText: _obscure,
                        textInputAction: TextInputAction.done,
                        decoration: const InputDecoration(
                          labelText: 'Confirmer le mot de passe *',
                          prefixIcon: Icon(Icons.lock_reset_outlined),
                        ),
                        validator: (value) => value != _password.text
                            ? 'Les mots de passe ne correspondent pas.'
                            : null,
                        onFieldSubmitted: (_) => _submit(),
                      ),
                      if (error != null) ...<Widget>[
                        const SizedBox(height: 12),
                        Semantics(
                          liveRegion: true,
                          child: Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: theme.colorScheme.errorContainer,
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              error,
                              style: TextStyle(
                                  color: theme.colorScheme.onErrorContainer),
                            ),
                          ),
                        ),
                      ],
                      const SizedBox(height: 20),
                      FilledButton(
                        onPressed: busy ? null : _submit,
                        child: busy
                            ? const Row(
                                mainAxisSize: MainAxisSize.min,
                                children: <Widget>[
                                  SizedBox(
                                    height: 18,
                                    width: 18,
                                    child: CircularProgressIndicator(
                                        strokeWidth: 2),
                                  ),
                                  SizedBox(width: 10),
                                  Text('Création en cours…'),
                                ],
                              )
                            : const Text('Créer mon compte'),
                      ),
                      if (widget.onLogin != null) ...<Widget>[
                        const SizedBox(height: 8),
                        TextButton(
                          onPressed: busy ? null : widget.onLogin,
                          child: const Text('J’ai déjà un compte'),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
