import 'dart:async';

import 'package:flutter/material.dart';

import '../../../core/formatting/formatters.dart';
import '../../../core/network/api_client.dart';
import '../../../core/ui/responsive.dart';
import '../../../core/ui/status_views.dart';
import '../../auth/application/session_controller.dart';
import '../data/crm_repository.dart';
import '../domain/crm_api_models.dart';
import 'contact_detail_screen.dart';
import 'crm_dialogs.dart';

enum _CrmTab { contacts, followUps }

class CrmScreen extends StatefulWidget {
  const CrmScreen({
    required this.session,
    this.repository,
    this.onOpenContact,
    this.initialContact,
    super.key,
  });

  final SessionController session;
  final CrmRepository? repository;
  final ValueChanged<String>? onOpenContact;
  final CrmContact? initialContact;

  @override
  State<CrmScreen> createState() => _CrmScreenState();
}

class _CrmScreenState extends State<CrmScreen> {
  late final CrmRepository _repository =
      widget.repository ?? CrmRepository(widget.session.repository.api);

  final TextEditingController _search = TextEditingController();
  Timer? _debounce;

  List<CrmContact> _contacts = const <CrmContact>[];
  List<CrmFollowUp> _followUps = const <CrmFollowUp>[];
  CrmContact? _selected;
  CrmContactFilter _filter = CrmContactFilter.all.first;
  _CrmTab _tab = _CrmTab.contacts;
  final Set<String> _completing = <String>{};
  bool _loading = true;
  bool _saving = false;
  String? _error;
  String? _followUpsError;

  /// Incremented on every reload so a slow response cannot overwrite the
  /// results of a newer search or filter change.
  int _loadGeneration = 0;

  bool get _canWrite => widget.session.can('crm:write');

  @override
  void initState() {
    super.initState();
    _selected = widget.initialContact;
    _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  Future<void> _load({bool showSpinner = true}) async {
    final generation = ++_loadGeneration;
    if (showSpinner && mounted) setState(() => _loading = true);
    try {
      final contacts = await _repository.contacts(
        query: _search.text,
        role: _filter.role,
      );
      var followUps = _followUps;
      String? followUpsError;
      try {
        followUps = await _repository.automaticFollowUps();
      } on ApiException catch (error) {
        followUpsError = error.message;
      }
      if (!mounted || generation != _loadGeneration) return;
      setState(() {
        _contacts = contacts;
        _followUps = followUps;
        _followUpsError = followUpsError;
        _error = null;
        _loading = false;
        final selectedId = _selected?.id;
        if (selectedId != null) {
          _selected = contacts.cast<CrmContact?>().firstWhere(
                (contact) => contact?.id == selectedId,
                orElse: () => null,
              );
        }
      });
    } on ApiException catch (error) {
      if (!mounted || generation != _loadGeneration) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    } catch (_) {
      if (!mounted || generation != _loadGeneration) return;
      setState(() {
        _error = 'Impossible de charger le CRM.';
        _loading = false;
      });
    }
  }

  void _onSearchChanged(String _) {
    setState(() {});
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () => _load());
  }

  Future<void> _createContact() async {
    final draft = await showNewContactDialog(context);
    if (draft == null) return;
    setState(() => _saving = true);
    try {
      final created = await _repository.createContact(
        fullName: draft.fullName,
        email: draft.email,
        phone: draft.phone,
        city: draft.city,
        budgetEuro: draft.budgetEuro,
        role: draft.role.code,
        consentGranted: draft.consentGranted,
        countryCode: draft.countryCode,
      );
      if (!mounted) return;
      _showMessage('Contact « ${created.fullName} » créé.');
      await _load();
      if (created.id.isNotEmpty && mounted) {
        final wide = isExpandedWidth(MediaQuery.sizeOf(context).width);
        if (wide) {
          setState(() => _selected = created);
        }
      }
    } on ApiException catch (error) {
      if (mounted) _showMessage(error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _completeFollowUp(CrmFollowUp task) async {
    if (_completing.contains(task.id)) return;
    setState(() => _completing.add(task.id));
    try {
      await _repository.completeFollowUp(task.id);
      if (!mounted) return;
      _showMessage('Relance terminée.');
      await _load(showSpinner: false);
    } on ApiException catch (error) {
      if (mounted) _showMessage(error.message);
    } finally {
      if (mounted) setState(() => _completing.remove(task.id));
    }
  }

  void _openContact(CrmContact contact) {
    final wide = isExpandedWidth(MediaQuery.sizeOf(context).width);
    if (wide) {
      setState(() => _selected = contact);
      return;
    }
    if (widget.onOpenContact != null) {
      widget.onOpenContact!(contact.id);
      return;
    }
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => ContactDetailScreen(
          session: widget.session,
          repository: _repository,
          contactId: contact.id,
          initialContact: contact,
        ),
      ),
    );
  }

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('CRM & Contacts', overflow: TextOverflow.ellipsis),
        actions: <Widget>[
          IconButton(
            tooltip: 'Actualiser',
            onPressed: _loading ? null : () => _load(),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      floatingActionButton: _canWrite
          ? FloatingActionButton.extended(
              onPressed: _saving ? null : _createContact,
              icon: const Icon(Icons.person_add_alt_1),
              label: const Text('Nouveau contact'),
            )
          : null,
      body: SafeArea(
        child: Column(
          children: <Widget>[
            if (widget.session.isOffline)
              OfflineBanner(onRefresh: () => _load(showSpinner: false)),
            if (_loading && _contacts.isNotEmpty)
              const LinearProgressIndicator(minHeight: 2),
            Expanded(
              child: LayoutBuilder(
                builder: (context, constraints) {
                  final wide = constraints.maxWidth >= Breakpoints.medium;
                  final panel = _buildListPanel();
                  if (!wide) return panel;
                  return Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      SizedBox(width: 400, child: panel),
                      const VerticalDivider(width: 1),
                      Expanded(
                        child: _selected == null
                            ? const EmptyView(
                                icon: Icons.person_search_outlined,
                                title: 'Sélectionnez un contact',
                                message:
                                    'La fiche détaillée et les notes privées '
                                    's’affichent ici sur grand écran.',
                              )
                            : ContactDetailView(
                                key: ValueKey<String>(_selected!.id),
                                session: widget.session,
                                repository: _repository,
                                contactId: _selected!.id,
                                initialContact: _selected,
                                embedded: true,
                              ),
                      ),
                    ],
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildListPanel() => Column(
        children: <Widget>[
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
            child: TextField(
              controller: _search,
              textInputAction: TextInputAction.search,
              onChanged: _onSearchChanged,
              onSubmitted: (_) => _load(),
              decoration: InputDecoration(
                hintText: 'Rechercher un contact',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _search.text.isEmpty
                    ? null
                    : IconButton(
                        tooltip: 'Effacer la recherche',
                        onPressed: () {
                          _search.clear();
                          _load();
                        },
                        icon: const Icon(Icons.clear),
                      ),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Wrap(
              spacing: 8,
              runSpacing: 4,
              children: CrmContactFilter.all
                  .map((filter) => ChoiceChip(
                        label: Text(filter.label),
                        selected: _filter == filter,
                        onSelected: (_) {
                          setState(() => _filter = filter);
                          _load();
                        },
                      ))
                  .toList(growable: false),
            ),
          ),
          const SizedBox(height: 4),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: SegmentedButton<_CrmTab>(
                segments: <ButtonSegment<_CrmTab>>[
                  ButtonSegment<_CrmTab>(
                    value: _CrmTab.contacts,
                    icon: const Icon(Icons.people_outline),
                    label: Text('Contacts (${_contacts.length})'),
                  ),
                  ButtonSegment<_CrmTab>(
                    value: _CrmTab.followUps,
                    icon: const Icon(Icons.notifications_active_outlined),
                    label: Text('Relances (${_followUps.length})'),
                  ),
                ],
                selected: <_CrmTab>{_tab},
                onSelectionChanged: (selection) =>
                    setState(() => _tab = selection.first),
              ),
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child:
                _tab == _CrmTab.contacts ? _buildContacts() : _buildFollowUps(),
          ),
        ],
      );

  Widget _buildContacts() {
    if (_loading && _contacts.isEmpty) {
      return const LoadingView(label: 'Chargement des contacts…');
    }
    if (_error != null && _contacts.isEmpty) {
      return ErrorView(message: _error!, onRetry: () => _load());
    }
    if (_contacts.isEmpty) {
      final searching = _search.text.trim().isNotEmpty || _filter.role != null;
      return EmptyView(
        icon: Icons.people_outline,
        title: searching ? 'Aucun contact trouvé' : 'Aucun contact',
        message: searching
            ? 'Ajustez la recherche ou le filtre de rôle.'
            : 'Créez votre premier contact pour démarrer le suivi.',
        action: _canWrite && !searching
            ? FilledButton.icon(
                onPressed: _saving ? null : _createContact,
                icon: const Icon(Icons.person_add_alt_1),
                label: const Text('Nouveau contact'),
              )
            : null,
      );
    }
    return RefreshIndicator(
      onRefresh: () => _load(showSpinner: false),
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(12, 0, 12, 96),
        itemCount: _contacts.length,
        itemBuilder: (context, index) {
          final contact = _contacts[index];
          return _ContactTile(
            contact: contact,
            selected: _selected?.id == contact.id,
            onTap: () => _openContact(contact),
          );
        },
      ),
    );
  }

  Widget _buildFollowUps() {
    if (_followUpsError != null && _followUps.isEmpty) {
      return ErrorView(
        message: _followUpsError!,
        onRetry: () => _load(showSpinner: false),
      );
    }
    if (_followUps.isEmpty) {
      return const EmptyView(
        icon: Icons.notifications_none,
        title: 'Aucune relance à traiter',
        message: 'Les relances automatiques apparaîtront ici.',
      );
    }
    return RefreshIndicator(
      onRefresh: () => _load(showSpinner: false),
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(12, 0, 12, 96),
        itemCount: _followUps.length,
        itemBuilder: (context, index) {
          final task = _followUps[index];
          return _FollowUpTile(
            task: task,
            busy: _completing.contains(task.id),
            canWrite: _canWrite,
            onComplete: () => _completeFollowUp(task),
          );
        },
      ),
    );
  }
}

class _ContactTile extends StatelessWidget {
  const _ContactTile({
    required this.contact,
    required this.selected,
    required this.onTap,
  });

  final CrmContact contact;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final subtitle = <String>[
      contact.roleLabel,
      if (contact.city.isNotEmpty) contact.city,
      if (contact.email.isNotEmpty) contact.email,
      if (contact.phone.isNotEmpty) contact.phone,
    ].join(' • ');
    return Semantics(
      button: true,
      selected: selected,
      onTap: onTap,
      excludeSemantics: true,
      label: '${contact.fullName}. $subtitle',
      child: Card(
        color: selected ? theme.colorScheme.primaryContainer : null,
        child: ListTile(
          leading: CircleAvatar(child: Text(initialsOf(contact.fullName))),
          title: Text(contact.fullName,
              maxLines: 1, overflow: TextOverflow.ellipsis),
          subtitle:
              Text(subtitle, maxLines: 2, overflow: TextOverflow.ellipsis),
          trailing: const Icon(Icons.chevron_right),
          onTap: onTap,
        ),
      ),
    );
  }
}

class _FollowUpTile extends StatelessWidget {
  const _FollowUpTile({
    required this.task,
    required this.busy,
    required this.canWrite,
    required this.onComplete,
  });

  final CrmFollowUp task;
  final bool busy;
  final bool canWrite;
  final VoidCallback onComplete;

  Color _priorityColor(BuildContext context) => switch (task.priority) {
        'HIGH' => Theme.of(context).colorScheme.error,
        'LOW' => Theme.of(context).colorScheme.outline,
        _ => Theme.of(context).colorScheme.primary,
      };

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final details = <String>[
      if (task.contactName.isNotEmpty) task.contactName,
      if (task.reason.isNotEmpty) task.reason,
      if (task.dueAt.isNotEmpty) 'Échéance ${formatIsoDate(task.dueAt)}',
    ].join(' • ');
    return Card(
      child: ListTile(
        leading: Icon(
          task.completed
              ? Icons.check_circle
              : Icons.notifications_active_outlined,
          color: task.completed
              ? theme.colorScheme.primary
              : _priorityColor(context),
        ),
        title: Text(
          task.title,
          style: task.completed
              ? const TextStyle(decoration: TextDecoration.lineThrough)
              : null,
        ),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            if (details.isNotEmpty) Text(details),
            const SizedBox(height: 4),
            Wrap(
              spacing: 6,
              children: <Widget>[
                Chip(
                  visualDensity: VisualDensity.compact,
                  label: Text(task.priorityLabel),
                  side: BorderSide(color: _priorityColor(context)),
                ),
                if (task.autoGenerated)
                  const Chip(
                    visualDensity: VisualDensity.compact,
                    label: Text('Auto'),
                  ),
              ],
            ),
          ],
        ),
        trailing: canWrite && !task.completed
            ? IconButton(
                tooltip: 'Terminer la relance',
                onPressed: busy ? null : onComplete,
                icon: busy
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.check_circle_outline),
              )
            : null,
      ),
    );
  }
}
