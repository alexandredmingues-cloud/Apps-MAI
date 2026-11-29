import 'package:flutter_test/flutter_test.dart';
import 'package:mon_agent_mobile/core/ui/responsive.dart';

void main() {
  test('les points de rupture pilotent les colonnes de modules', () {
    expect(moduleColumns(400), 1);
    expect(moduleColumns(759), 1);
    expect(moduleColumns(760), 2);
    expect(moduleColumns(1199), 2);
    expect(moduleColumns(1200), 3);
  });

  test('les largeurs compactes et étendues sont cohérentes', () {
    expect(isCompactWidth(599), isTrue);
    expect(isCompactWidth(600), isFalse);
    expect(isExpandedWidth(899), isFalse);
    expect(isExpandedWidth(900), isTrue);
  });
}
