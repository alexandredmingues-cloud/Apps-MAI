import 'package:flutter/material.dart';

import '../../../core/formatting/formatters.dart';
import '../../../core/network/api_client.dart';
import '../../../core/ui/status_views.dart';
import '../../auth/application/session_controller.dart';
import '../data/crm_repository.dart';
import '../domain/crm_api_models.dart';
import 'crm_dialogs.dart';

class ContactDetailScreen extends StatelessWidget {
  const ContactDetailScreen({
    required this.session,
    required this.repository,
    required this.contactId,
    this.initialContact,
    super.key,
  });

  final SessionController session;
  final CrmRepository repository;
  final String contactId;
  final CrmContact? initialContact;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Text('Fiche contact', overflow: TextOverflow.ellipsis),
        ),
        body: ContactDetailView(
          session: session,
          repository: repository,
          contactId: contactId,
          initialContact: initialContact,
        ),
      );
}

/// Renders the contact sheet. Used both as a full page (mobile) and inside the
/// wide CRM master-detail pane (embedded), hence no Scaffold/AppBar here.
class ContactDetailView extends StatefulWidget {
  const ContactDetailView({
    required this.session,
    required this.repository,
    required this.contactId,
    this.initialContact,
    this.embedded = false,
    super.key,
  });

  final SessionController session;
  final CrmRepository repository;
  final String contactId;
  final CrmContact? initialContact;
  final bool embedded;

  @override
  State<ContactDetailView> createState() => _ContactDetailViewState();
}

class _ContactDetailViewState extends State<ContactDetailView> {
  CrmContact? _contact;
  List<CrmPrivateNote> _notes = const <CrmPrivateNote>[];
  bool _loading = true;
  bool _loadingNotes = false;
  bool _saving = false;
  String? _error;
  String? _notesError;

  /// Incremented on every reload so a slow response for a previous contact
  /// cannot overwrite the state of the contact currently displayed.
  int _loadGeneration = 0;

  bool get _canReadNotes => widget.session.can('private_notes:read');
  bool get _canWriteNotes => widget.session.can('private_notes:write');

  @override
  void initState() {
    super.initState();
    _contact = widget.initialContact;
    _loading = _contact == null;
    _load();
  }

  @override
  void didUpdateWidget(ContactDetailView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.contactId != widget.contactId) {
      _contact = widget.initialContact;
      _notes = const <CrmPrivateNote>[];
      _notesError = null;
      _error = null;
      _loading = _contact == null;
      _load();
    }
  }

  Future<void> _load() async {
    final generation = ++_loadGeneration;
    await _loadContact(generation: generation);
    if (!mounted || generation != _loadGeneration) return;
    await _loadNotes(generation: generation);
  }

  Future<void> _loadContact({int? generation}) async {
    final requestGeneration = generation ?? _loadGeneration;
    try {
      final contact = await widget.repository.contactById(widget.contactId);
      if (!mounted || requestGeneration != _loadGeneration) return;
      setState(() {
        _contact = contact;
        _error = contact == null
            ? 'Ce contact est introuvable ou hors de votre agence.'
            : null;
        _loading = false;
      });
    } on ApiException catch (error) {
      if (!mounted || requestGeneration != _loadGeneration) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    } catch (_) {
      if (!mounted || requestGeneration != _loadGeneration) return;
      setState(() {
        _error = 'Impossible de charger la fiche contact.';
        _loading = false;
      });
    }
  }

  Future<void> _loadNotes({int? generation}) async {
    final requestGeneration = generation ?? _loadGeneration;
    if (!mounted || !_canReadNotes || _contact == null) return;
    setState(() {
      _loadingNotes = true;
      _notesError = null;
    });
    try {
      final notes = await widget.repository.privateNotes(widget.contactId);
      if (!mounted || requestGeneration != _loadGeneration) return;
      setState(() => _notes = notes);
    } on ApiException catch (error) {
      if (!mounted || requestGeneration != _loadGeneration) return;
      setState(() {
        _notesError = error.kind == ApiErrorKind.forbidden
            ? 'Notes privées non autorisées pour votre rôle.'
            : error.message;
      });
    } catch (_) {
      if (!mounted || requestGeneration != _loadGeneration) return;
      setState(() => _notesError = 'Notes privées indisponibles.');
    } finally {
      if (mounted && requestGeneration == _loadGeneration) {
        setState(() => _loadingNotes = false);
      }
    }
  }

  Future<void> _addExchange() async {
    final contact = _contact;
    if (contact == null) return;
    final draft = await showExchangeDialog(context, contact);
    if (draft == null) return;
    setState(() => _saving = true);
    try {
      await widget.repository.addExchange(
        contact.id,
        draft.summary,
        channel: draft.channel,
      );
      if (!mounted) return;
      _showMessage('Échange enregistré (${draft.channel.label}).');
      await _loadContact();
    } on ApiException catch (error) {
      if (mounted) _showMessage(error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _addNote() async {
    final contact = _contact;
    if (contact == null || !_canWriteNotes) return;
    final content = await showNoteDialog(context, contact);
    if (content == null) return;
    setState(() => _saving = true);
    try {
      await widget.repository.addPrivateNote(contact.id, content);
      if (!mounted) return;
      _showMessage('Note privée ajoutée.');
      await _loadNotes();
    } on ApiException catch (error) {
      if (mounted) _showMessage(error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    if (_loading && _contact == null) {
      return const LoadingView(label: 'Chargement de la fiche contact…');
    }
    final contact = _contact;
    if (contact == null) {
      return ErrorView(
        message: _error ?? 'Contact introuvable.',
        onRetry: _loadContact,
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: EdgeInsets.fromLTRB(
          widget.embedded ? 16 : 20,
          16,
          widget.embedded ? 16 : 20,
          32,
        ),
        children: <Widget>[
          _Header(contact: contact),
          if (_error != null) ...<Widget>[
            const SizedBox(height: 12),
            _InlineMessage(message: _error!),
          ],
          const SizedBox(height: 16),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: <Widget>[
              FilledButton.tonalIcon(
                onPressed: _saving ? null : _addExchange,
                icon: const Icon(Icons.note_add_outlined),
                label: const Text('Ajouter un échange'),
              ),
              if (_canWriteNotes)
                OutlinedButton.icon(
                  onPressed: _saving ? null : _addNote,
                  icon: const Icon(Icons.lock_outline),
                  label: const Text('Note privée'),
                ),
              IconButton(
                tooltip: 'Actualiser la fiche',
                onPressed: _saving ? null : _load,
                icon: const Icon(Icons.refresh),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _Section(
            title: 'Coordonnées',
            children: <Widget>[
              _InfoTile(
                icon: Icons.mail_outline,
                label: 'E-mail',
                value: contact.email.isEmpty ? 'Non renseigné' : contact.email,
              ),
              _InfoTile(
                icon: Icons.phone_outlined,
                label: 'Téléphone',
                value: contact.phone.isEmpty ? 'Non renseigné' : contact.phone,
              ),
              _InfoTile(
                icon: Icons.location_city_outlined,
                label: 'Ville',
                value: contact.city.isEmpty ? 'Non renseignée' : contact.city,
              ),
              _InfoTile(
                icon: Icons.public_outlined,
                label: 'Pays',
                value: contact.countryCode.isEmpty ? 'FR' : contact.countryCode,
              ),
            ],
          ),
          const SizedBox(height: 12),
          _Section(
            title: 'Projet',
            children: <Widget>[
              _InfoTile(
                icon: Icons.badge_outlined,
                label: 'Type de contact',
                value: contact.roleLabel,
              ),
              _InfoTile(
                icon: Icons.euro_outlined,
                label: 'Budget',
                value: contact.budgetEuro > 0
                    ? formatEuro(contact.budgetEuro)
                    : 'Non renseigné',
              ),
              _InfoTile(
                icon: Icons.timeline_outlined,
                label: 'Créé le',
                value: contact.createdAt.isEmpty
                    ? 'Non renseigné'
                    : formatIsoDateTime(contact.createdAt),
              ),
              _InfoTile(
                icon: Icons.schedule_outlined,
                label: 'Dernier contact',
                value: contact.lastContactAt.isEmpty
                    ? 'Aucun échange enregistré'
                    : formatIsoDateTime(contact.lastContactAt),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _Section(
            title: 'Suivi commercial',
            children: <Widget>[
              _StatusTile(
                label: 'Documents manquants',
                active: contact.hasMissingDocs,
                activeText: 'À compléter',
                inactiveText: 'Complet',
              ),
              _InfoTile(
                icon: Icons.hourglass_bottom_outlined,
                label: 'Offre en attente',
                value: contact.pendingOfferDays > 0
                    ? '${contact.pendingOfferDays} jour(s)'
                    : 'Aucune offre en attente',
              ),
              _InfoTile(
                icon: Icons.visibility_outlined,
                label: 'Dernière visite',
                value: contact.lastVisitDaysAgo == null
                    ? 'Aucune visite'
                    : 'Il y a ${contact.lastVisitDaysAgo} jour(s)',
              ),
            ],
          ),
          const SizedBox(height: 12),
          _Section(
            title: 'RGPD et rétention',
            children: <Widget>[
              _StatusTile(
                label: 'Consentement',
                active: contact.consentGranted,
                activeText: 'Accordé',
                inactiveText: 'Absent',
                invertColor: true,
              ),
              _InfoTile(
                icon: Icons.gavel_outlined,
                label: 'Base légale',
                value: contact.legalBasis.isEmpty
                    ? 'Non renseignée'
                    : contact.legalBasis,
              ),
              _InfoTile(
                icon: Icons.event_busy_outlined,
                label: 'Conservation jusqu’au',
                value: contact.retentionUntil.isEmpty
                    ? 'Non définie'
                    : formatIsoDate(contact.retentionUntil),
              ),
              if (contact.isRetentionExpired)
                const _InlineMessage(
                  message: 'La durée de conservation est dépassée : purge ou '
                      'anonymisation à traiter côté serveur.',
                ),
              if (contact.isAnonymized)
                const _InlineMessage(
                  message: 'Ce contact a été anonymisé côté serveur.',
                ),
            ],
          ),
          const SizedBox(height: 12),
          _NotesSection(
            canRead: _canReadNotes,
            canWrite: _canWriteNotes,
            loading: _loadingNotes,
            error: _notesError,
            notes: _notes,
            onAdd: _saving ? null : _addNote,
            onRetry: _loadNotes,
          ),
        ],
      ),
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({required this.contact});

  final CrmContact contact;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            CircleAvatar(
              radius: 26,
              child: Text(initialsOf(contact.fullName)),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Semantics(
                    header: true,
                    child: Text(contact.fullName,
                        style: theme.textTheme.titleLarge),
                  ),
                  const SizedBox(height: 4),
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: <Widget>[
                      Chip(
                        visualDensity: VisualDensity.compact,
                        label: Text(contact.roleLabel),
                      ),
                      if (contact.city.isNotEmpty)
                        Text(contact.city, style: theme.textTheme.bodyMedium),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Section extends StatelessWidget {
  const _Section({required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
                child: Semantics(
                  header: true,
                  child: Text(
                    title,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                ),
              ),
              ...children,
            ],
          ),
        ),
      );
}

class _InfoTile extends StatelessWidget {
  const _InfoTile({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => ListTile(
        dense: true,
        leading: Icon(icon, size: 20),
        title: Text(label, style: Theme.of(context).textTheme.labelMedium),
        subtitle: SelectableText(value),
      );
}

class _StatusTile extends StatelessWidget {
  const _StatusTile({
    required this.label,
    required this.active,
    required this.activeText,
    required this.inactiveText,
    this.invertColor = false,
  });

  final String label;
  final bool active;
  final String activeText;
  final String inactiveText;
  final bool invertColor;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final positive = invertColor ? active : !active;
    final color = positive ? scheme.primary : scheme.error;
    return ListTile(
      dense: true,
      leading: Icon(positive ? Icons.check_circle_outline : Icons.error_outline,
          size: 20, color: color),
      title: Text(label, style: Theme.of(context).textTheme.labelMedium),
      subtitle: Text(active ? activeText : inactiveText),
    );
  }
}

class _NotesSection extends StatelessWidget {
  const _NotesSection({
    required this.canRead,
    required this.canWrite,
    required this.loading,
    required this.error,
    required this.notes,
    required this.onAdd,
    required this.onRetry,
  });

  final bool canRead;
  final bool canWrite;
  final bool loading;
  final String? error;
  final List<CrmPrivateNote> notes;
  final VoidCallback? onAdd;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: <Widget>[
            Row(
              children: <Widget>[
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text('Notes privées',
                        style: theme.textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w700)),
                  ),
                ),
                if (canWrite)
                  IconButton(
                    tooltip: 'Ajouter une note privée',
                    onPressed: onAdd,
                    icon: const Icon(Icons.add_comment_outlined),
                  ),
              ],
            ),
            if (!canRead)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: Text(
                  'Votre rôle ne permet pas de consulter les notes privées.',
                ),
              )
            else if (loading)
              const Padding(
                padding: EdgeInsets.all(12),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (error != null)
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  _InlineMessage(message: error!),
                  TextButton.icon(
                    onPressed: onRetry,
                    icon: const Icon(Icons.refresh),
                    label: const Text('Réessayer'),
                  ),
                ],
              )
            else if (notes.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: Text('Aucune note privée pour ce contact.'),
              )
            else
              ...notes.map(
                (note) => ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.sticky_note_2_outlined),
                  title: Text(note.content),
                  subtitle: Text(
                    note.createdAt.isEmpty
                        ? 'Date inconnue'
                        : formatIsoDateTime(note.createdAt),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _InlineMessage extends StatelessWidget {
  const _InlineMessage({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Semantics(
      liveRegion: true,
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: scheme.errorContainer,
          borderRadius: BorderRadius.circular(8),
        ),
        child: Row(
          children: <Widget>[
            Icon(Icons.info_outline, color: scheme.onErrorContainer, size: 20),
            const SizedBox(width: 8),
            Expanded(
              child: Text(message,
                  style: TextStyle(color: scheme.onErrorContainer)),
            ),
          ],
        ),
      ),
    );
  }
}
