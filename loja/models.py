from django.conf import settings
from django.db import models

from cardapio.models import Produto


class Encomenda(models.Model):
    FORMAS = [
        ("retirada", "Retirada na loja (sem taxa)"),
        ("entrega", "Entrega"),
    ]
    ZONAS = [
        ("", "—"),
        ("1", "Zona 1 · R$ 6,00"),
        ("2", "Zona 2 · R$ 8,00"),
        ("3", "Zona 3 · R$ 10,00"),
    ]
    STATUS_ENTREGA = [
        ("recebido", "Recebido"),
        ("em_preparo", "Em preparo"),
        ("saiu_para_entrega", "Saiu para entrega"),
        ("entregue", "Entregue"),
    ]

    nome = models.CharField("Nome", max_length=100)
    telefone = models.CharField("Telefone", max_length=20)
    data_entrega = models.DateField("Data de entrega")
    forma = models.CharField("Entrega ou retirada", max_length=8, choices=FORMAS)
    zona = models.CharField("Zona (só na entrega)", max_length=1, choices=ZONAS, blank=True)
    endereco = models.CharField("Endereço (só na entrega)", max_length=150, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="encomendas",
        null=True,
        blank=True,
    )
    produtos = models.ManyToManyField(
        Produto,
        through="ItemEncomenda",
        related_name="encomendas",
    )
    status_entrega = models.CharField(
        "Status da entrega",
        max_length=20,
        choices=STATUS_ENTREGA,
        default="recebido",
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nome} - encomenda {self.pk} ({self.data_entrega})"


class ItemEncomenda(models.Model):
    TAMANHOS = [
        ("", "—"),
        ("1", "1 kg"),
        ("1.5", "1,5 kg"),
        ("2", "2 kg"),
        ("3", "3 kg"),
    ]

    encomenda = models.ForeignKey(
        Encomenda,
        on_delete=models.CASCADE,
        related_name="itens",
    )
    produto = models.ForeignKey(
        Produto,
        on_delete=models.PROTECT,
        related_name="itens_encomenda",
    )
    sabor = models.CharField("Sabor", max_length=50, blank=True)
    quantidade = models.IntegerField("Quantidade")
    kg = models.CharField(
        "Tamanho (só bolo de festa)",
        max_length=3,
        choices=TAMANHOS,
        blank=True,
    )
    sem_lactose = models.BooleanField("Sem lactose", default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("encomenda", "produto"),
                name="loja_item_encomenda_unico_produto",
            )
        ]

    def __str__(self):
        return f"{self.quantidade} × {self.produto.nome}"
