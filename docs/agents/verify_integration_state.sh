#!/usr/bin/env bash
# Vérifications documentaires d'intégration. Ne modifie rien, ne contacte aucun service.
set -u

BASE="${BASE:-origin/main}"
DEDICATED_BRANCH="agent/integration-orchestration"
PR4_BRANCH="migration/flutter-multiplatform-2026-11"
AGENT_BRANCHES=(
  "origin/agent/security-rls-auth"
  "origin/agent/backend-api-storage"
  "origin/agent/flutter-multiplatform"
  "origin/agent/crm-real-estate"
  "origin/agent/qa-performance"
  "origin/agent/integration-orchestration"
)

FAIL=0
WARN=0
pass() { printf 'PASS  %s\n' "$*"; }
warn() { printf 'WARN  %s\n' "$*"; WARN=$((WARN + 1)); }
fail() { printf 'FAIL  %s\n' "$*"; FAIL=$((FAIL + 1)); }

current="$(git branch --show-current)"
if [ "$current" = "$DEDICATED_BRANCH" ]; then
  pass "branche courante = $DEDICATED_BRANCH"
else
  fail "branche courante = '$current' (attendu '$DEDICATED_BRANCH')"
fi

if ! git rev-parse --verify --quiet "$BASE" >/dev/null; then
  fail "référence $BASE introuvable"
  exit 1
fi
pass "référence $BASE = $(git rev-parse --short "$BASE")"

if git rev-parse --verify --quiet main >/dev/null; then
  if [ "$(git rev-parse main)" = "$(git rev-parse "$BASE")" ]; then
    pass "main local aligné sur $BASE (aucun commit local sur main)"
  else
    fail "main local diffère de $BASE : vérifier qu'aucun commit n'a été ajouté à main"
  fi
fi

for branch in "${AGENT_BRANCHES[@]}"; do
  if git rev-parse --verify --quiet "$branch" >/dev/null; then
    pass "branche présente : $branch ($(git rev-parse --short "$branch"))"
  else
    fail "branche absente : $branch"
  fi
done

base_commit="$(git merge-base "$BASE" HEAD)"
echo
echo "Diff de la branche courante vs $BASE :"
git --no-pager diff --stat "$base_commit" HEAD
echo

scope_ok=1
while IFS= read -r file; do
  case "$file" in
    docs/agent-reports/*|docs/agents/*|.github/pull_request_template.md) ;;
    *) fail "fichier hors périmètre dans le diff : $file"; scope_ok=0 ;;
  esac
done < <(git diff --name-only "$base_commit" HEAD)
[ "$scope_ok" -eq 1 ] && pass "tous les fichiers modifiés sont dans le périmètre autorisé"

if git merge-base --is-ancestor "origin/$PR4_BRANCH" "origin/agent/flutter-multiplatform" 2>/dev/null; then
  pass "PR #4 est un ancêtre de agent/flutter-multiplatform (branche = PR4 + commit docs)"
else
  warn "agent/flutter-multiplatform ne contient plus le tip actuel de PR #4 : rebase nécessaire"
fi

echo
echo "Fichiers modifiés par plusieurs branches agent :"
declare -A seen
for branch in "${AGENT_BRANCHES[@]}"; do
  mb="$(git merge-base "$BASE" "$branch")" || continue
  while IFS= read -r file; do
    [ -n "$file" ] || continue
    seen["$file"]="${seen[$file]:-} $branch"
  done < <(git diff --name-only "$mb" "$branch")
done
dup_out="$(mktemp)"
for file in "${!seen[@]}"; do
  count="$(wc -w <<<"${seen[$file]}")"
  if [ "$count" -gt 1 ]; then
    hashes="$(for b in ${seen[$file]}; do git rev-parse "$b:$file" 2>/dev/null; done | sort -u | wc -l)"
    if [ "$hashes" -gt 1 ]; then
      warn "doublon divergent : $file ($count branches, $hashes variantes) → conflit probable"
    else
      pass "doublon identique : $file ($count branches)"
    fi
  fi
done >"$dup_out"
sort "$dup_out"
rm -f "$dup_out"

echo
echo "Têtes Alembic divergentes (migrations ajoutées par branche, union des révisions) :"
tmp="$(mktemp)"
# Révisions de la base main, pour ne pas signaler comme "parent absent" une migration inchangée.
while IFS= read -r file; do
  case "$file" in
    *.py) ;;
    *) continue ;;
  esac
  content="$(git show "origin/main:monty-saas/backend/alembic/versions/$file" 2>/dev/null)" || continue
  rev="$(sed -n 's/^revision[[:space:]]*=[[:space:]]*["'\'']\([^"'\'']*\)["'\''].*/\1/p' <<<"$content" | head -n1)"
  down="$(sed -n 's/^down_revision[[:space:]]*=[[:space:]]*["'\'']\([^"'\'']*\)["'\''].*/\1/p' <<<"$content" | head -n1)"
  [ -n "$rev" ] && down="${down:-__ROOT__}" && printf '%s\t%s\n' "$down" "$rev" >>"$tmp"
done < <(git ls-tree --name-only origin/main:monty-saas/backend/alembic/versions)
for ref in $(git for-each-ref --format='%(refname:short)' refs/remotes/origin | grep -v 'origin/HEAD'); do
  mb="$(git merge-base "$BASE" "$ref" 2>/dev/null)" || continue
  while IFS= read -r file; do
    case "$file" in
      monty-saas/backend/alembic/versions/*.py) ;;
      *) continue ;;
    esac
    content="$(git show "$ref:$file" 2>/dev/null)" || continue
    rev="$(sed -n 's/^revision[[:space:]]*=[[:space:]]*["'\'']\([^"'\'']*\)["'\''].*/\1/p' <<<"$content" | head -n1)"
    down="$(sed -n 's/^down_revision[[:space:]]*=[[:space:]]*["'\'']\([^"'\'']*\)["'\''].*/\1/p' <<<"$content" | head -n1)"
    if [ -z "$down" ] && grep -q 'resolve_down_revision' <<<"$content"; then
      down="$(sed -n 's/^_BASE_PARENT[[:space:]]*=[[:space:]]*["'\'']\([^"'\'']*\)["'\''].*/\1/p' <<<"$content" | head -n1)"
    fi
    [ -n "$rev" ] && down="${down:-__ROOT__}" && printf '%s\t%s\n' "$down" "$rev" >>"$tmp"
  done < <(git diff --name-only "$mb" "$ref" -- monty-saas/backend/alembic/versions 2>/dev/null)
done
collisions="$(sort -u "$tmp" | awk -F'\t' '{revs[$1]=revs[$1]" "$2; count[$1]++} END {for (d in count) if (count[d]>1) print d":"revs[d]}' | sort)"
if [ -n "$collisions" ]; then
  while IFS= read -r line; do
    warn "plusieurs révisions filles pour $line → têtes Alembic multiples"
  done <<<"$collisions"
else
  pass "aucune collision directe de révision Alembic détectée"
fi

same_prefix="$(sort -u "$tmp" | awk -F'\t' '{split($2,p,"_"); key=p[1]; ids[key]=ids[key]" "$2; count[key]++} END {for (k in count) if (count[k]>1) print k":"ids[k]}' | sort)"
if [ -n "$same_prefix" ]; then
  while IFS= read -r line; do
    warn "préfixe numérique réutilisé par plusieurs révisions : $line"
  done <<<"$same_prefix"
fi

cut -f2 "$tmp" | sort -u >"$tmp.revs"
missing="$(awk -F'\t' 'NR==FNR{revs[$1]=1; next} $1!="__ROOT__" && !($1 in revs){print $1" -> "$2}' "$tmp.revs" "$tmp" | sort -u)"
if [ -n "$missing" ]; then
  while IFS= read -r line; do
    warn "révision parente absente de l'union : $line"
  done <<<"$missing"
fi
rm -f "$tmp" "$tmp.revs"

echo
if [ "$FAIL" -eq 0 ]; then
  echo "RÉSULTAT : OK ($WARN avertissement(s), 0 échec bloquant)"
  exit 0
fi
echo "RÉSULTAT : KO ($FAIL échec(s), $WARN avertissement(s))"
exit 1
