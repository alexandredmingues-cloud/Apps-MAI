import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../../../core/formatting/formatters.dart';
import '../../../core/ui/responsive.dart';
import '../../../core/ui/status_views.dart';
import '../../auth/application/session_controller.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({
    required this.session,
    this.onOpenCrm,
    this.onSignOut,
    this.onRefreshSession,
    super.key,
  });

  final SessionController session;
  final VoidCallback? onOpenCrm;
  final Future<void> Function()? onSignOut;
  final Future<void> Function()? onRefreshSession;

  Future<void> _confirmSignOut(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Déconnexion'),
        content: const Text(
          'La session locale sera effacée sur cet appareil. Confirmer ?',
        ),
        actions: <Widget>[
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Annuler'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Se déconnecter'),
          ),
        ],
      ),
    );
    if (confirmed == true) await onSignOut?.call();
  }

  @override
  Widget build(BuildContext context) {
    final user = session.session;
    if (user == null) {
      return const Scaffold(
          body: LoadingView(label: 'Ouverture de la session…'));
    }
    final theme = Theme.of(context);
    final width = MediaQuery.sizeOf(context).width;
    final columns = moduleColumns(width);
    final canReadCrm = session.can('crm:read');

    final modules = <_ModuleSpec>[
      _ModuleSpec(
        icon: Icons.people_alt_outlined,
        title: 'CRM & Contacts',
        detail: 'Prospects, clients et suivi commercial',
        enabled: canReadCrm,
        onTap: onOpenCrm,
        unavailableReason: 'Votre rôle n’ouvre pas le module CRM.',
      ),
      const _ModuleSpec(
        icon: Icons.home_work_outlined,
        title: 'Biens immobiliers',
        detail: 'Portefeuille, mandats et visites',
        enabled: false,
        unavailableReason: 'Bientôt disponible',
      ),
      const _ModuleSpec(
        icon: Icons.calculate_outlined,
        title: 'Estimation & DVF',
        detail: 'Valeurs, comparables et analyse de marché',
        enabled: false,
        unavailableReason: 'Bientôt disponible',
      ),
      const _ModuleSpec(
        icon: Icons.calendar_month_outlined,
        title: 'Agenda & Relances',
        detail: 'Actions à venir et échéances',
        enabled: false,
        unavailableReason: 'Bientôt disponible',
      ),
      const _ModuleSpec(
        icon: Icons.folder_open_outlined,
        title: 'Documents',
        detail: 'Dossiers vendeurs et acquéreurs',
        enabled: false,
        unavailableReason: 'Bientôt disponible',
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('MON-AGENT', overflow: TextOverflow.ellipsis),
        actions: <Widget>[
          if (onRefreshSession != null)
            IconButton(
              tooltip: 'Actualiser la session',
              onPressed: () => onRefreshSession!.call(),
              icon: const Icon(Icons.sync),
            ),
          IconButton(
            tooltip: 'Déconnexion',
            onPressed: () => _confirmSignOut(context),
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: onRefreshSession ?? () async {},
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            children: <Widget>[
              if (session.isOffline) OfflineBanner(onRefresh: onRefreshSession),
              if (session.error != null)
                MaterialBanner(
                  leading: const Icon(Icons.info_outline),
                  content: Text(session.error!),
                  actions: <Widget>[
                    TextButton(
                      onPressed: session.clearError,
                      child: const Text('Fermer'),
                    ),
                  ],
                ),
              AdaptivePage(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: <Widget>[
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Row(
                          children: <Widget>[
                            CircleAvatar(
                              radius: 28,
                              backgroundColor:
                                  brandColor.withValues(alpha: 0.12),
                              child: Text(
                                initialsOf(user.effectiveDisplayName),
                                style: const TextStyle(
                                  color: brandColor,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 18,
                                ),
                              ),
                            ),
                            const SizedBox(width: 16),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: <Widget>[
                                  Semantics(
                                    header: true,
                                    child: Text(
                                      'Bonjour ${user.effectiveDisplayName}',
                                      style: theme.textTheme.headlineSmall,
                                    ),
                                  ),
                                  const SizedBox(height: 2),
                                  Text(user.roleLabel,
                                      style: theme.textTheme.titleMedium),
                                  if (user.agencyName.isNotEmpty)
                                    Text(user.agencyName,
                                        style: theme.textTheme.bodyMedium),
                                  if (session.isOffline) ...<Widget>[
                                    const SizedBox(height: 6),
                                    const Align(
                                      alignment: Alignment.centerLeft,
                                      child: Chip(
                                        avatar: Icon(Icons.cloud_off_outlined,
                                            size: 18),
                                        label: Text('Hors ligne'),
                                      ),
                                    ),
                                  ],
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    if (user.email.isNotEmpty)
                      ListTile(
                        leading: const Icon(Icons.mail_outline),
                        title: Text(user.email),
                        subtitle: const Text('Compte connecté'),
                      ),
                    const SizedBox(height: 24),
                    Semantics(
                      header: true,
                      child: Text('Votre espace immobilier',
                          style: theme.textTheme.titleLarge
                              ?.copyWith(fontWeight: FontWeight.bold)),
                    ),
                    const SizedBox(height: 12),
                    LayoutBuilder(
                      builder: (context, constraints) {
                        const spacing = 12.0;
                        final cardWidth =
                            (constraints.maxWidth - spacing * (columns - 1)) /
                                columns;
                        return Wrap(
                          spacing: spacing,
                          runSpacing: spacing,
                          children: modules
                              .map((module) => SizedBox(
                                    width: cardWidth,
                                    child: _ModuleCard(module: module),
                                  ))
                              .toList(),
                        );
                      },
                    ),
                    const SizedBox(height: 20),
                    const Text(
                      'Les modules métier seront activés progressivement après '
                      'raccordement et tests des API.',
                      style: TextStyle(color: Colors.black54),
                    ),
                    const SizedBox(height: 24),
                    _SessionCard(session: session),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ModuleSpec {
  const _ModuleSpec({
    required this.icon,
    required this.title,
    required this.detail,
    required this.enabled,
    this.onTap,
    this.unavailableReason,
  });

  final IconData icon;
  final String title;
  final String detail;
  final bool enabled;
  final VoidCallback? onTap;
  final String? unavailableReason;
}

class _ModuleCard extends StatelessWidget {
  const _ModuleCard({required this.module});

  final _ModuleSpec module;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final reason = module.unavailableReason;
    final enabled = module.enabled && module.onTap != null;
    return Semantics(
      button: true,
      enabled: enabled,
      onTap: enabled ? module.onTap : null,
      excludeSemantics: true,
      label: '${module.title}. ${module.detail}'
          '${enabled ? '' : '. ${reason ?? 'Indisponible'}'}',
      child: Card(
        margin: EdgeInsets.zero,
        child: InkWell(
          borderRadius: BorderRadius.circular(12),
          onTap: enabled ? module.onTap : null,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: <Widget>[
                Icon(
                  module.icon,
                  color: enabled ? brandColor : theme.colorScheme.outline,
                  size: 30,
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(module.title,
                          style: theme.textTheme.titleMedium?.copyWith(
                            color: enabled
                                ? null
                                : theme.colorScheme.onSurfaceVariant,
                          )),
                      const SizedBox(height: 2),
                      Text(module.detail, style: theme.textTheme.bodySmall),
                      if (!enabled && reason != null) ...<Widget>[
                        const SizedBox(height: 6),
                        Text(
                          reason,
                          style: theme.textTheme.labelSmall?.copyWith(
                            color: theme.colorScheme.outline,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                Icon(
                  enabled ? Icons.chevron_right : Icons.lock_outline,
                  color: theme.colorScheme.outline,
                  size: 20,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SessionCard extends StatelessWidget {
  const _SessionCard({required this.session});

  final SessionController session;

  @override
  Widget build(BuildContext context) {
    final user = session.session;
    if (user == null) return const SizedBox.shrink();
    final expiry = user.expiresAt;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text('Session', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Text('Rôle : ${user.roleLabel}'),
            if (user.agencyName.isNotEmpty) Text('Agence : ${user.agencyName}'),
            Text('Permissions actives : ${user.permissions.length}'),
            if (expiry != null)
              Text(
                  'Jeton valable jusqu’au ${formatIsoDateTime(expiry.toIso8601String())}'),
            if (expiry == null)
              const Text('Expiration du jeton gérée par le serveur.'),
          ],
        ),
      ),
    );
  }
}
