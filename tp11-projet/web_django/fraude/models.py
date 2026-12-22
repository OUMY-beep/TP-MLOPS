from django.db import models


class Verification(models.Model):
    date = models.DateTimeField(auto_now_add=True)
    montant = models.FloatField()
    anciennete = models.IntegerField()
    freq_24h = models.IntegerField()
    nuit = models.BooleanField()
    probabilite = models.FloatField()
    fraude = models.BooleanField()
    id_requete = models.CharField(max_length=16)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date:%Y-%m-%d %H:%M} — {self.id_requete}"
