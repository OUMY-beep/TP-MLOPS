import 'package:flutter/material.dart';

import 'config.dart';
import 'service_fraude.dart';

void main() => runApp(const MaterialApp(home: EcranVerification()));

class EcranVerification extends StatefulWidget {
  const EcranVerification({super.key});

  @override
  State<EcranVerification> createState() => _EcranVerificationState();
}

class _EcranVerificationState extends State<EcranVerification> {
  final ServiceFraude service = ServiceFraude(urlApi, cleApi);
  final TextEditingController montant = TextEditingController(text: '1800');
  final TextEditingController anciennete = TextEditingController(text: '30');
  final TextEditingController freq24h = TextEditingController(text: '4');
  bool nuit = true;
  bool enCours = false;
  Prediction? resultat;
  String? erreur;

  @override
  void dispose() {
    montant.dispose();
    anciennete.dispose();
    freq24h.dispose();
    super.dispose();
  }

  Future<void> verifier() async {
    setState(() {
      enCours = true;
      resultat = null;
      erreur = null;
    });
    try {
      final prediction = await service.predire({
        'montant': num.tryParse(montant.text) ?? -1,
        'anciennete': int.tryParse(anciennete.text) ?? -1,
        'freq_24h': int.tryParse(freq24h.text) ?? -1,
        'nuit': nuit ? 1 : 0,
      });
      if (mounted) setState(() => resultat = prediction);
    } on ErreurService catch (exception) {
      if (mounted) setState(() => erreur = exception.message);
    } finally {
      if (mounted) setState(() => enCours = false);
    }
  }

  Widget champ(String label, TextEditingController controller) => TextField(
        controller: controller,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: InputDecoration(labelText: label),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Controle de fraude')),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            champ('Montant (MAD)', montant),
            champ('Anciennete du compte (mois)', anciennete),
            champ('Operations sur 24 h', freq24h),
            SwitchListTile(
              title: const Text('Operation de nuit'),
              value: nuit,
              onChanged: (value) => setState(() => nuit = value),
            ),
            FilledButton(
              onPressed: enCours ? null : verifier,
              child: enCours
                  ? const CircularProgressIndicator()
                  : const Text('Verifier'),
            ),
            if (resultat case final prediction?)
              Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Text(
                  '${prediction.fraude ? 'Fraude probable' : 'Transaction normale'} : '
                  'probabilite ${prediction.probabilite.toStringAsFixed(4)}\n'
                  'modele ${prediction.versionModele} - ref. ${prediction.idRequete}',
                ),
              ),
            if (erreur case final message?)
              Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Text(message, style: const TextStyle(color: Colors.red)),
              ),
          ],
        ),
      );
}
