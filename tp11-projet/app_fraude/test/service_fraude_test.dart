import 'dart:convert';

import 'package:app_fraude/service_fraude.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';
import 'package:http/http.dart' as http;

void main() {
  test('decodes the model response', () async {
    final service = ServiceFraude(
      'http://localhost:8000',
      'test-key',
      client: MockClient((request) async {
        expect(request.url.path, '/v1/predict');
        expect(request.headers['X-API-Key'], 'test-key');
        return http.Response(
          jsonEncode({
            'fraude': true,
            'probabilite': 0.9311,
            'version_modele': '1.0.0',
            'id_requete': 'a1b2c3d4',
          }),
          200,
        );
      }),
    );

    final prediction = await service.predire({
      'montant': 1800,
      'anciennete': 30,
      'freq_24h': 4,
      'nuit': 1,
    });

    expect(prediction.fraude, isTrue);
    expect(prediction.probabilite, 0.9311);
    expect(prediction.idRequete, 'a1b2c3d4');
  });

  test('turns validation responses into a user-safe message', () async {
    final service = ServiceFraude(
      'http://localhost:8000',
      'test-key',
      client: MockClient((_) async => http.Response('{}', 422)),
    );

    await expectLater(
      service.predire({'montant': -5}),
      throwsA(
        isA<ErreurService>().having(
          (error) => error.message,
          'message',
          'Donnees saisies invalides.',
        ),
      ),
    );
  });
}
