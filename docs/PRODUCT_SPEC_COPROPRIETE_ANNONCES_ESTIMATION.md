# MON-AGENT — Spécifications fonctionnelles étendues
## Estimation, copropriété & documents, annonces immobilières, CRM et automatisations

> Document de cadrage destiné à tous les agents du projet. Il complète `docs/PRODUCT_ROADMAP_CHATBOT_ESTIMATION_MICROLOCALE.md`.
> Statut : exigences à auditer et construire. Ce document ne certifie pas que les fonctionnalités existent déjà.
> Règle : ne pas modifier `main`, ne pas fusionner sans validation explicite.

## 1. Vision produit et principes d'architecture

MON-AGENT doit réunir dans une plateforme cohérente les outils du professionnel immobilier et les services utiles aux particuliers : CRM, biens, estimation, prospection, annonces, copropriété, documents, espace client, visites, offres, matching, chatbot et automatisations.

Principes :
- Une source de vérité par objet métier ; éviter les doublons entre modules.
- Architecture multi-agence / multi-tenant dès la conception.
- Séparation stricte des données et documents par agence, utilisateur, client et dossier.
- API backend sécurisées ; le frontend ne décide jamais seul des autorisations.
- Historique et audit des actions sensibles.
- Imports idempotents, traçables et réversibles.
- Interfaces utilisables sur mobile et Web.
- Les fonctionnalités simulées doivent être clairement signalées et ne jamais se faire passer pour des données réelles.
- Privilégier les services gratuits ou à coût nul au démarrage, mais ne pas sacrifier la sécurité ni la conformité.

## 2. Estimation immobilière : spécification opérationnelle

Voir aussi le document détaillé sur le moteur d'estimation micro-locale. Compléments attendus :

### 2.1 Fiche d'estimation persistante
Chaque estimation doit conserver :
- bien concerné et version des caractéristiques utilisées ;
- adresse normalisée, coordonnées et qualité du géocodage ;
- surface, typologie, étage, époque, état, DPE, annexes et caractéristiques connues ;
- références comparables et provenance de chacune ;
- date de calcul, version de l'algorithme et version des données ;
- valeur centrale, fourchette, hypothèses, niveau de confiance et limites ;
- auteur, modifications manuelles et justification ;
- historique des estimations précédentes, sans écrasement silencieux.

### 2.2 Références et analyse
- Historiser les transactions DVF et les références autorisées.
- Dédupliquer les transactions et signaler les ventes atypiques.
- Pouvoir exclure une référence avec un motif documenté.
- Afficher la distance à vol d'oiseau et, si une donnée fiable existe, la distance/temps de trajet séparément.
- Ne pas afficher une adresse précise de transaction si la source ne l'autorise pas.
- Expliquer les écarts entre estimation automatique, prix conseillé par le professionnel et prix de vente final.

### 2.3 Suivi de performance
- Mesurer les écarts sur ventes conclues et données fiables.
- Rapports par secteur, typologie, tranche de prix et période.
- Ne jamais utiliser un prix d'annonce comme vérité terrain.
- Ne pas réentraîner automatiquement un modèle à partir d'une correction isolée ou d'un prix final non vérifié.

## 3. Dossiers copropriété et stockage documentaire

### 3.1 Objectif
Créer un véritable espace « Dossier copropriété » lié à chaque immeuble / copropriété et réutilisable depuis les fiches biens, vendeurs, acquéreurs et transactions. Il ne doit pas s'agir d'un simple champ texte ou d'un dossier public partagé.

### 3.2 Arborescence logique recommandée
L'arborescence peut être présentée comme des dossiers virtuels en base, avec les fichiers stockés dans un stockage privé :

- Copropriétés/
  - [Copropriété]/
    - 00_Identité_et_administration/
      - fiche copropriété, syndic, conseil syndical, coordonnées, lots ;
    - 01_Règlement_et_état_descriptif/
      - règlement de copropriété, EDD, modificatifs ;
    - 02_AG_et_procès_verbaux/
      - convocations, PV d'assemblées générales, résolutions ;
    - 03_Finances_et_charges/
      - budgets, appels de fonds, relevés, charges des derniers exercices ;
    - 04_Travaux_et_maintenance/
      - devis, contrats, factures, carnet d'entretien, plan pluriannuel de travaux ;
    - 05_Diagnostics_et_performance/
      - DPE collectif, DTG, PPPT, audits et diagnostics ;
    - 06_Assurances_et_sinistres/
      - contrats, attestations, déclarations et suivi des sinistres ;
    - 07_Juridique_et_contentieux/
      - documents autorisés, procédures et correspondances ;
    - 08_Ventes_et_dossiers_lots/
      - pièces propres à un lot et dossier de vente, avec droits restreints ;
    - 09_Correspondances/
      - échanges et courriers classés ;
    - 10_Archives/
      - versions antérieures et documents obsolètes.

Cette arborescence est logique : les chemins réels de stockage doivent être opaques, non devinables et non accessibles publiquement.

### 3.3 Métadonnées de chaque document
Enregistrer au minimum :
- identifiant, copropriété, lot éventuel et dossier lié ;
- catégorie, type de document, titre et description ;
- date du document, date d'import, période couverte ;
- émetteur / source, auteur de l'import ;
- version, statut (à vérifier, validé, obsolète, archivé) ;
- visibilité et droits d'accès ;
- empreinte cryptographique pour détecter les doublons / altérations ;
- type MIME, taille, état d'analyse antivirus ;
- résultat OCR et état d'extraction, sans remplacer le fichier original ;
- durée de conservation et éventuelle date de suppression.

### 3.4 Stockage et sécurité
- Utiliser un bucket privé Supabase Storage ou le stockage déjà retenu dans l'architecture après audit.
- Ne jamais rendre le bucket public pour simplifier l'accès.
- Accès par URL signée de courte durée après contrôle serveur des droits.
- Politiques RLS et règles Storage vérifiées pour chaque rôle et tenant.
- Vérifier les droits sur le document et son parent (agence, copropriété, lot, dossier client).
- Contrôler type réel du fichier, taille, extension, antivirus et fichiers malveillants.
- Chiffrer en transit et s'appuyer sur le chiffrement au repos du fournisseur.
- Journaliser consultation, téléchargement, remplacement, partage, archivage et suppression.
- Prévoir sauvegarde, restauration et procédure de récupération.
- Les documents de vente ne doivent pas être visibles par tous les utilisateurs de la copropriété.
- Prévoir partage temporaire avec notaire, syndic ou client, révocable et limité aux documents autorisés.
- Définir les durées de conservation, la suppression et les obligations RGPD avec une politique documentée.

### 3.5 OCR, recherche et classement
- OCR asynchrone côté serveur, sans bloquer l'upload.
- Détection du type de document avec score de confiance.
- Extraction de métadonnées et dates, avec validation humaine si ambigu.
- Recherche plein texte dans les documents autorisés.
- Indexation séparée par tenant et contrôles d'accès au moment de la recherche, pas uniquement à l'indexation.
- Conserver le document original ; toute version corrigée ou annotée doit rester distincte et historisée.
- L'IA peut résumer un PV ou signaler des points à vérifier, mais doit citer les pages/extraits sources et signaler les incertitudes.
- Ne jamais présenter un résumé IA comme un avis juridique.

### 3.6 Assistant copropriété et état daté préparatoire
Fonctionnalités à auditer et concevoir :
- synthèse de la copropriété à partir des pièces autorisées ;
- extraction des charges, budgets, travaux votés et procédures ;
- préparation d'un état daté à partir des trois derniers relevés/appels de charges fournis, si suffisants ;
- liste des pièces manquantes et incohérences ;
- génération d'un brouillon clairement marqué « À vérifier / non officiel » ;
- validation par le professionnel et transmission uniquement après contrôle.
L'état daté officiel relève du syndic et de la procédure applicable : MON-AGENT ne doit jamais faire croire que son brouillon remplace le document officiel.

### 3.7 Critères d'acceptation copropriété
- Upload, classement, visualisation, téléchargement et archivage fonctionnent réellement.
- Un utilisateur d'une autre agence ne peut ni lister ni télécharger les fichiers.
- Un client ne voit que les documents qui lui ont été explicitement partagés.
- Les URLs signées expirent et ne contournent pas les permissions.
- Les logs ne contiennent pas le contenu des documents ni de données sensibles inutiles.
- Tests d'accès négatifs multi-tenant et par rôle réussis.
- Restauration d'un document supprimé/archivé testée selon la politique retenue.
- OCR et résumé IA traçables, avec validation humaine pour les données critiques.

## 4. Collecte, import et suivi des annonces immobilières

### 4.1 Objectif
Centraliser dans MON-AGENT les annonces utiles à la prospection et à la veille concurrentielle, sans dépendre d'une collecte fragile ou non autorisée. Distinguer strictement :
1. annonces de l'agence / mandats propres ;
2. annonces de partenaires ou flux autorisés ;
3. annonces importées par l'utilisateur (URL, fichier, email, saisie manuelle) ;
4. annonces publiques observées dans le cadre d'une source autorisée ;
5. transactions réellement vendues (source DVF ou autre source vérifiée).

Une annonce n'est jamais une preuve de vente ni une transaction DVF.

### 4.2 Portails à étudier — connecteurs non présumés disponibles
Auditer les conditions d'accès, API officielles, flux partenaires, licences et possibilités d'import pour les portails pertinents en France, par exemple :
- Leboncoin ;
- SeLoger ;
- Bien'ici ;
- PAP ;
- Logic-Immo ;
- Figaro Immobilier ;
- Green-Acres ;
- portails de réseaux/agences partenaires ;
- sites d'agences locales et sources de mandats internes.

Cette liste est une liste d'étude, pas une autorisation de scraping ni une affirmation qu'une API publique existe.

### 4.3 Méthodes d'acquisition acceptables
Ordre de préférence :
1. API officielle ou contrat/flux partenaire autorisé.
2. Flux d'annonces fourni par l'agence ou le réseau, avec droits de réutilisation confirmés.
3. Emails d'alertes reçus par l'utilisateur, importés via une intégration autorisée ou transfert explicite.
4. Import manuel d'une URL ou d'un fichier par l'utilisateur, avec extraction limitée aux contenus qu'il est autorisé à traiter.
5. Connecteur navigateur uniquement si les conditions du site, les permissions et le cadre juridique le permettent explicitement.

Interdictions :
- ne pas contourner CAPTCHA, authentification, paywall, limites de débit ou protections anti-bot ;
- ne pas usurper des comptes ou collecter des données privées ;
- ne pas contourner les CGU, robots ou mesures techniques ;
- ne pas réhéberger photos, textes ou coordonnées sans droits ;
- ne pas automatiser un scraping massif non autorisé.
Si aucune méthode autorisée n'existe, documenter le blocage et proposer import manuel / flux partenaire plutôt qu'un contournement.

### 4.4 Modèle de données « annonce »
Champs possibles, selon droits et disponibilité :
- source et identifiant externe ;
- URL canonique et date de collecte ;
- titre, description, type de bien, prix affiché, surface, pièces ;
- localisation à la granularité permise ;
- coordonnées du professionnel/publicateur uniquement si légalement disponibles et nécessaires ;
- URL des images plutôt que copie non autorisée ;
- statut observé (active, retirée, expirée, inconnue) et date de dernière vérification ;
- historique des changements de prix et de statut ;
- provenance, méthode d'import et preuve de consentement/droits ;
- empreinte de déduplication et lien vers annonce canonique ;
- rattachement éventuel à un prospect, un bien, une estimation ou une opportunité CRM.

Minimiser les données personnelles. Définir une base légale, une finalité, une durée de conservation et les droits d'accès/suppression avant toute collecte de coordonnées de particuliers.

### 4.5 Déduplication et suivi
- Dédupliquer par identifiant source, URL canonique, caractéristiques et similarité contrôlée.
- Garder une trace des annonces fusionnées et permettre la correction manuelle.
- Suivre les baisses/hausses de prix, republications et retraits uniquement si les conditions de la source l'autorisent.
- Ne pas conclure automatiquement qu'un bien est vendu lorsqu'une annonce disparaît.
- Détecter les doublons multi-portails sans fusionner des biens distincts.
- Prévoir fréquence de vérification respectant les limites contractuelles et techniques de chaque source.
- Mettre en quarantaine les données mal formées ou non attribuées.

### 4.6 Interface et usages métier
- Tableau de veille avec filtres par secteur, budget, typologie, surface, source, date et statut.
- Carte avec localisation selon la précision autorisée.
- Comparaison des annonces concurrentes.
- Historique de prix et de publication.
- Création d'une tâche de prospection depuis une annonce.
- Liaison avec contact, vendeur, acquéreur, bien et estimation.
- Notes privées et suivi des actions de l'agent.
- Alertes configurables et dédoublonnées.
- Import/export contrôlé.
- Séparation visuelle entre annonces, mandats internes et ventes enregistrées.

### 4.7 Critères d'acceptation annonces
- Chaque annonce affiche sa source et sa date de dernière vérification.
- Le connecteur respecte les conditions d'accès documentées.
- Les données non autorisées ne sont ni extraites ni conservées.
- La déduplication ne détruit pas les données sources.
- Les annonces retirées ne sont pas automatiquement marquées « vendues ».
- Les alertes ne sont pas dupliquées et peuvent être désactivées.
- Les données d'un tenant ne sont pas visibles par un autre tenant.
- Les tests couvrent panne source, quotas, données invalides, doublons et révocation d'accès.

## 5. Connexions entre les modules

Les modules doivent partager les mêmes entités métier :
- Agence / tenant ;
- Utilisateur / rôle ;
- Contact / prospect / client ;
- Bien / lot / copropriété ;
- Estimation et références comparables ;
- Annonce et source ;
- Dossier documentaire et fichier ;
- Mandat / transaction / visite / offre ;
- Conversation IA et actions autorisées.

Exemples de parcours :
1. Une annonce autorisée est importée → dédupliquée → secteur identifié → tâche de prospection créée → contact ajouté après validation.
2. Un bien est créé → adresse géocodée → copropriété rapprochée si possible → estimation calculée → rapport sauvegardé.
3. Un vendeur prépare une vente → dossier copropriété associé → pièces manquantes identifiées → brouillon de synthèse préparé.
4. Le chatbot répond à une question → consulte uniquement les données autorisées → fournit des liens vers les objets internes → demande confirmation avant une action.
5. Une vente est conclue et documentée → résultat de vente ajouté à l'historique → évaluation de la performance du moteur, sans réentraînement aveugle.

## 6. Modèle de sécurité commun

- Tenant ID dérivé de la session côté serveur, jamais accepté comme preuve d'autorisation depuis le client.
- RLS sur toutes les tables exposées et policies Storage testées.
- Vérification d'autorisation sur chaque endpoint, RPC, tâche asynchrone et téléchargement.
- Accès document/annonce/estimation contrôlé par rôle, tenant et relation métier.
- Secrets uniquement dans le gestionnaire de secrets serveur.
- Limitation de débit et protections contre abus sur ingestion, OCR et IA.
- Quotas par tenant et budgets contrôlés.
- Audit des imports, exports, partages, changements et suppressions.
- Protection des données personnelles et des documents sensibles.
- Tests d'isolation négatifs obligatoires avant mise en production.

## 7. Découpage en lots et ordre de réalisation

### Lot A — Audit de l'existant
Inventorier CRM, annonces, biens, estimation, copropriété, documents, Supabase Storage, tables, RLS, routes et tests. Ne rien reconstruire avant ce constat.

### Lot B — Fondations données et sécurité
Modèle tenant, permissions, stockage privé, audit logs, migrations réversibles, sauvegarde et tests inter-agences.

### Lot C — Dossier copropriété
Arborescence virtuelle, upload sécurisé, métadonnées, versions, OCR, recherche, partage temporaire et dossier de lot.

### Lot D — Collecte d'annonces autorisée
Moteur d'import commun, adaptateurs de sources autorisées, import manuel/URL/email, déduplication, historique et tableau de veille.

### Lot E — Estimation
Géocodage, données DVF et comparables, moteur explicable, rapport, validation professionnelle et évaluation statistique.

### Lot F — Connexion IA et CRM
Chatbot avec outils limités, recherche autorisée, synthèses sourcées, actions confirmées et suivi de coût.

### Lot G — Qualité et production
Tests fonctionnels, sécurité, charge, sauvegarde/restauration, observabilité, conformité, coûts et rollback.

Chaque lot doit être découpé en issues petites, assignées et non redondantes. Ne pas ouvrir de chantiers concurrents sur les mêmes fichiers sans coordination.

## 8. Répartition des responsabilités agents

- **Manus :** chef d'orchestre ; transforme ce document en issues, identifie dépendances, assigne et suit les blocages, coordonne les branches.
- **Hands :** audit sécurité et corrections ciblées, stockage, RLS, intégration et tests de non-régression.
- **Claude Code / agent principal :** architecture et implémentation des lots validés, migrations et tests.
- **GPT-6 :** revue indépendante des preuves, sécurité, qualité des données, tests, conformité et décisions de fusion.
- **OpenHands :** tâches autonomes isolées et vérifiables, jamais de modifications non coordonnées sur les mêmes fichiers.

Tous les agents doivent mettre à jour GitHub : issue liée, branche, fichiers, tests, captures/logs expurgés, risques, coûts et procédure de rollback.

## 9. Definition of Done

Une fonctionnalité est « terminée à vérifier » uniquement si le code est présent et les tests associés sont exécutés. Elle devient « validée » après :
- preuve reproductible de fonctionnement de bout en bout ;
- tests positifs et négatifs ;
- contrôle RLS et isolation multi-tenant ;
- absence de secret ou donnée personnelle dans les logs ;
- vérification des licences et conditions des sources ;
- documentation et procédure de rollback ;
- revue indépendante.

Une maquette, un bouton sans backend, un flux fictif, une annonce simulée, un document non protégé ou une estimation non mesurée ne sont pas des fonctionnalités terminées.
