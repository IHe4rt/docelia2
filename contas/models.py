from django.conf import settings
from django.db import models, transaction


class Perfil(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil_conta",
    )
    telefone = models.CharField("Telefone", max_length=20)

    def __str__(self):
        return f"Perfil de {self.usuario}"


class Endereco(models.Model):
    ZONAS = [
        ("1", "Zona 1 · R$ 6,00"),
        ("2", "Zona 2 · R$ 8,00"),
        ("3", "Zona 3 · R$ 10,00"),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enderecos_entrega",
    )
    apelido = models.CharField("Identificação", max_length=40)
    endereco = models.CharField("Endereço", max_length=150)
    zona = models.CharField("Zona", max_length=1, choices=ZONAS)
    padrao = models.BooleanField("Endereço padrão", default=False)

    class Meta:
        ordering = ("-padrao", "apelido", "pk")
        constraints = [
            models.UniqueConstraint(
                fields=("usuario",),
                condition=models.Q(padrao=True),
                name="contas_um_endereco_padrao_por_usuario",
            )
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.padrao:
                type(self).objects.filter(
                    usuario=self.usuario,
                    padrao=True,
                ).exclude(pk=self.pk).update(padrao=False)
            elif not self.pk and not type(self).objects.filter(
                usuario=self.usuario,
                padrao=True,
            ).exists():
                self.padrao = True
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.apelido} · {self.endereco}"
