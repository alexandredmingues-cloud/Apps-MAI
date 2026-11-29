import 'package:flutter_test/flutter_test.dart';
import 'package:mon_agent_mobile/core/formatting/formatters.dart';

void main() {
  test('formatEuro applique les séparateurs de milliers français', () {
    expect(formatEuro(0), '0 €');
    expect(formatEuro(950), '950 €');
    expect(formatEuro(250000), '250 000 €');
    expect(formatEuro(1250000), '1 250 000 €');
    expect(formatEuro(-1500), '−1 500 €');
  });

  test('formatIsoDate et formatIsoDateTime restent lisibles', () {
    expect(formatIsoDate('2026-11-27'), '27 novembre 2026');
    expect(formatIsoDateTime('2026-11-27T09:05:00Z'), contains('novembre 2026'));
    expect(formatIsoDate('not-a-date'), 'not-a-date');
    expect(formatIsoDateTime(''), '');
  });

  test('initialsOf gère les noms vides et composés', () {
    expect(initialsOf('Camille Martin'), 'CM');
    expect(initialsOf('  '), '?');
    expect(initialsOf('Camille'), 'C');
  });

  test('formatBudgetRange couvre les bornes optionnelles', () {
    expect(formatBudgetRange(0, 0), 'Non renseigné');
    expect(formatBudgetRange(0, 250000), 'Jusqu’à 250 000 €');
    expect(formatBudgetRange(150000, 0), 'À partir de 150 000 €');
    expect(formatBudgetRange(150000, 250000), '150 000 € – 250 000 €');
  });
}
