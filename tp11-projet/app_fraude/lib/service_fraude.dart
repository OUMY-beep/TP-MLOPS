import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

class Prediction {
  const Prediction({
    required this.fraude,
    required this.probabilite,
    required this.versionModele,
    required this.idRequete,
  });

  final bool fraude;
  final double probabilite;
  final String versionModele;
  final String idRequete;

  factory Prediction.depuisJson(Map<String, dynamic> json) => Prediction(
        fraude: json['fraude'] as bool,
        probabilite: (json['probabilite'] as num).toDouble(),
        versionModele: json['version_modele'] as String,
        idRequete: json['id_requete'] as String,
      );
}

class ErreurService implements Exception {
  const ErreurService(this.message);

  final String message;

  @override
  String toString() => message;
}

class ServiceFraude {
  ServiceFraude(
    this.urlBase,
    this.cle, {
    http.Client? client,
    this.delai = const Duration(seconds: 8),
  }) : _client = client ?? http.Client();

  final String urlBase;
  final String cle;
  final http.Client _client;
  final Duration delai;

  Future<Prediction> predire(Map<String, num> transaction) async {
    final http.Response response;
    try {
      response = await _client
          .post(
            Uri.parse('$urlBase/v1/predict'),
            headers: {
              'Content-Type': 'application/json',
              'X-API-Key': cle,
            },
            body: jsonEncode(transaction),
          )
          .timeout(delai);
    } on TimeoutException {
      throw const ErreurService('Le service ne repond pas, reessayez.');
    } on http.ClientException {
      throw const ErreurService('Pas de connexion au service.');
    }

    switch (response.statusCode) {
      case 200:
        return Prediction.depuisJson(
          jsonDecode(response.body) as Map<String, dynamic>,
        );
      case 401:
        throw const ErreurService('Application non autorisee.');
      case 422:
        throw const ErreurService('Donnees saisies invalides.');
      case 429:
        throw const ErreurService('Trop de demandes, patientez une minute.');
      default:
        throw ErreurService('Erreur du service (${response.statusCode}).');
    }
  }
}
