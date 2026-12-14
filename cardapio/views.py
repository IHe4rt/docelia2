# Ajuda: ninguém
from django.http import JsonResponse
from django.views import View
from django.views.generic import TemplateView

from .choices import Categoria
from .models import Produto


class CardapioView(TemplateView):
    template_name = "cardapio/cardapio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        categoria = self.request.GET.get("categoria", "")
        produtos = Produto.objects.filter(disponivel=True)
        if categoria:
            produtos = produtos.filter(categoria=categoria)

        context.update(
            {
                "produtos": produtos,
                "categorias": Categoria.choices,
                "categoria": categoria,
                "combo_produto": Produto.objects.filter(
                    disponivel=True,
                    categoria=Categoria.FESTA,
                ).order_by("nome").first(),
            }
        )
        return context


class CardapioJsonView(View):
    def get(self, request, *args, **kwargs):
        produtos = [
            {
                "id": produto.id,
                "nome": produto.nome,
                "categoria": produto.categoria,
                "descricao": produto.descricao,
                "preco": produto.preco,
                "disponivel": produto.disponivel,
            }
            for produto in Produto.objects.all()
        ]
        return JsonResponse(
            {
                "produtos": produtos,
                "qtd_produtos": len(produtos),
            }
        )
