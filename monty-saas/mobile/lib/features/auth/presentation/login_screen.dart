import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../application/session_controller.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({
    required this.session,
    required this.apiConfigured,
    this.onRegister,
    this.initialError,
    super.key,
  });

  final SessionController session;
  final bool apiConfigured;
  final VoidCallback? onRegister;
  final String? initialError;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _obscure = true;
  String? _localError;

  @override
  void initState() {
    super.initState();
    widget.session.addListener(_onSessionChanged);
  }

  @override
  void dispose() {
    widget.session.removeListener(_onSessionChanged);
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  void _onSessionChanged() {
    if (mounted) setState(() {});
  }

  Future<void> _submit() async {
    if (!widget.apiConfigured) {
      setState(() => _localError =
          'API_BASE_URL doit être configurée pour connecter MON-AGENT.');
      return;
    }
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() => _localError = null);
    FocusScope.of(context).unfocus();
    await widget.session.signIn(_email.text.trim(), _password.text);
  }

  String? get _visibleError =>
      _localError ?? widget.session.error ?? widget.initialError;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final busy = widget.session.isBusy;
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: AutofillGroup(
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      const Icon(Icons.apartment_rounded,
                          size: 56, color: brandColor),
                      const SizedBox(height: 12),
                      Semantics(
                        header: true,
                        child: Text(
                          'MON-AGENT',
                          textAlign: TextAlign.center,
                          style: theme.textTheme.headlineMedium?.copyWith(
                            color: brandColor,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                      const SizedBox(height: 8),
                      const Text('L’humain avant tout.',
                          textAlign: TextAlign.center),
                      const SizedBox(height: 32),
                      Semantics(
                        header: true,
                        child: Text('Connexion',
                            style: theme.textTheme.headlineSmall),
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        textInputAction: TextInputAction.next,
                        autofillHints: const <String>[
                          AutofillHints.username,
                          AutofillHints.email,
                        ],
                        decoration: const InputDecoration(
                          labelText: 'Adresse e-mail',
                          prefixIcon: Icon(Icons.mail_outline),
                        ),
                        validator: (value) {
                          final email = value?.trim() ?? '';
                          if (email.isEmpty || !email.contains('@')) {
                            return 'Adresse e-mail invalide.';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _password,
                        obscureText: _obscure,
                        textInputAction: TextInputAction.done,
                        autofillHints: const <String>[AutofillHints.password],
                        decoration: InputDecoration(
                          labelText: 'Mot de passe',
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
                        validator: (value) => (value ?? '').length < 8
                            ? '8 caractères minimum.'
                            : null,
                        onFieldSubmitted: (_) => _submit(),
                      ),
                      if (_visibleError != null) ...<Widget>[
                        const SizedBox(height: 12),
                        Semantics(
                          liveRegion: true,
                          child: Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: theme.colorScheme.errorContainer,
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Row(
                              children: <Widget>[
                                Icon(Icons.error_outline,
                                    color: theme.colorScheme.onErrorContainer),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    _visibleError!,
                                    style: TextStyle(
                                        color:
                                            theme.colorScheme.onErrorContainer),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                      if (!widget.apiConfigured) ...<Widget>[
                        const SizedBox(height: 12),
                        Card(
                          child: Padding(
                            padding: const EdgeInsets.all(12),
                            child: Row(
                              children: <Widget>[
                                const Icon(Icons.settings_outlined),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    'Build non raccordé au serveur. Fournissez '
                                    '--dart-define=API_BASE_URL=…',
                                    style: theme.textTheme.bodySmall,
                                  ),
                                ),
                              ],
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
                                  Text('Connexion en cours…'),
                                ],
                              )
                            : const Text('Se connecter'),
                      ),
                      if (widget.onRegister != null) ...<Widget>[
                        const SizedBox(height: 8),
                        TextButton(
                          onPressed: busy ? null : widget.onRegister,
                          child: const Text('Créer un compte'),
                        ),
                      ],
                      const SizedBox(height: 24),
                      const Text(
                        'Accès sécurisé • Android • iOS • Web',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: Colors.black54),
                      ),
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
