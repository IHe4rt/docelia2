from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .choices import Categoria

meu nome é claudia

class Produto(models.Model):
    nome = models.CharField("nome", max_length=80)
    categoria = models.CharField("categoria", max_length=10, choices=Categoria.choices)
    descricao = models.TextField("descrição", blank=True)
    imagem = models.ImageField("imagem", upload_to="produtos/", blank=True, default="")
    preco = models.DecimalField("preço", max_digits=7, decimal_places=2)
    unidade = models.CharField("unidade", max_length=20, default="unidade")
    so_sao_joao = models.BooleanField("só no São João", default=False)
    disponivel = models.BooleanField("disponível", default=True)

    class Meta:
        verbose_name = "produto"
        verbose_name_plural = "produtos"
        ordering = ["categoria", "nome"]

    def __str__(self):
        return self.nome

    def preco_formatado(self):
        return f"R$ {self.preco:.2f}".replace(".", ",")

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if update_fields is None and len(args) > 3:
            update_fields = args[3]
        imagem_esta_sendo_salva = update_fields is None or "imagem" in update_fields
        imagem_anterior = None
        if self.pk and imagem_esta_sendo_salva:
            try:
                imagem_anterior = type(self).objects.get(pk=self.pk).imagem
            except type(self).DoesNotExist:
                pass

        super().save(*args, **kwargs)

        if imagem_anterior and imagem_anterior.name != self.imagem.name:
            transaction.on_commit(lambda: imagem_anterior.delete(save=False))


@receiver(post_delete, sender=Produto)
def remover_imagem_do_produto_excluido(sender, instance, **kwargs):
    if instance.imagem:
        transaction.on_commit(lambda: instance.imagem.delete(save=False))

# Create your models here