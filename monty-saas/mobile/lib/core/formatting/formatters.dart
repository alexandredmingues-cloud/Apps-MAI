import 'package:flutter/widgets.dart';

/// Locale-free French formatting helpers so the client does not pull an extra
/// dependency just to render amounts and dates consistently.
String formatEuro(int amount) {
  final negative = amount < 0;
  final digits = amount.abs().toString();
  final buffer = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    if (i > 0 && (digits.length - i) % 3 == 0) buffer.write(' ');
    buffer.write(digits[i]);
  }
  return '${negative ? '−' : ''}$buffer €';
}

const _months = <String>[
  'janvier', 'février', 'mars', 'avril', 'mai', 'juin',
  'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre',
];

String formatIsoDate(String value) {
  final date = DateTime.tryParse(value);
  if (date == null) return value;
  return '${date.day} ${_months[date.month - 1]} ${date.year}';
}

String formatIsoDateTime(String value) {
  final date = DateTime.tryParse(value)?.toLocal();
  if (date == null) return value;
  final hour = date.hour.toString().padLeft(2, '0');
  final minute = date.minute.toString().padLeft(2, '0');
  return '${date.day} ${_months[date.month - 1]} ${date.year} à $hour:$minute';
}

String initialsOf(String name) {
  final parts =
      name.trim().split(RegExp(r'\s+')).where((part) => part.isNotEmpty).toList();
  if (parts.isEmpty) return '?';
  if (parts.length == 1) return parts.first.characters.first.toUpperCase();
  return '${parts.first.characters.first}${parts.last.characters.first}'
      .toUpperCase();
}

String formatBudgetRange(int min, int max) {
  if (min <= 0 && max <= 0) return 'Non renseigné';
  if (min <= 0) return 'Jusqu’à ${formatEuro(max)}';
  if (max <= 0) return 'À partir de ${formatEuro(min)}';
  return '${formatEuro(min)} – ${formatEuro(max)}';
}
