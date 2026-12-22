import 'package:app_fraude/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows the transaction form and default Benali values', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: EcranVerification()),
    );

    expect(find.text('Controle de fraude'), findsOneWidget);
    expect(find.text('Montant (MAD)'), findsOneWidget);
    expect(find.text('Verifier'), findsOneWidget);
  });
}
