from decimal import Decimal

from django.db import transaction

from cardapio.choices import Categoria
from cardapio.models import Produto

from .models import Encomenda

CHAVE_DA_SESSAO = "carrinho"
QUANTIDADE_MAXIMA = 50
TAMANHO_MAXIMO_SABOR = 50


def cabe_no_carrinho(produto):
    return produto.disponivel and produto.categoria != Categoria.FESTA


class Carrinho:
    def __init__(self, request):
        self.sessao = request.session
        self.linhas = self.sessao.get(CHAVE_DA_SESSAO, [])
        if not isinstance(self.linhas, list):
            self.linhas = []

    def linha_do(self, produto_id):
        for linha in self.linhas:
            try:
                if int(linha["produto"]) == int(produto_id):
                    return linha
            except (KeyError, TypeError, ValueError):
                continue
        return None

    def somar(self, produto, quantidade):
        if not cabe_no_carrinho(produto):
            raise ValueError("Este produto não pode ser adicionado ao carrinho.")
        try:
            quantidade = int(quantidade)
        except (TypeError, ValueError) as erro:
            raise ValueError("A quantidade precisa ser maior que zero.") from erro
        if quantidade < 1:
            raise ValueError("A quantidade precisa ser maior que zero.")

        linha = self.linha_do(produto.id)
        if linha is None:
            linha = {"produto": produto.id, "qtd": 0, "sabor": ""}
            self.linhas.append(linha)
        linha["qtd"] = min(
            int(linha.get("qtd", 0)) + quantidade,
            QUANTIDADE_MAXIMA,
        )
        self.sessao[CHAVE_DA_SESSAO] = self.linhas

    def atualizar(self, produto_id, quantidade, sabor):
        linha = self.linha_do(produto_id)
        if linha is None:
            raise ValueError("Produto não encontrado no carrinho.")

        try:
            quantidade = int(quantidade)
        except (TypeError, ValueError) as erro:
            raise ValueError("A quantidade precisa ser maior que zero.") from erro
        if quantidade < 1:
            raise ValueError("A quantidade precisa ser maior que zero.")

        sabor = (sabor or "").strip()
        if len(sabor) > TAMANHO_MAXIMO_SABOR:
            raise ValueError("O sabor deve ter no máximo 50 caracteres.")

        linha["qtd"] = min(quantidade, QUANTIDADE_MAXIMA)
        linha["sabor"] = sabor
        self.sessao[CHAVE_DA_SESSAO] = self.linhas

    def remover(self, produto_id):
        try:
            produto_id = int(produto_id)
        except (TypeError, ValueError):
            return

        linhas_restantes = []
        for linha in self.linhas:
            try:
                if int(linha["produto"]) != produto_id:
                    linhas_restantes.append(linha)
            except (KeyError, TypeError, ValueError):
                continue

        self.linhas = linhas_restantes
        if self.linhas:
            self.sessao[CHAVE_DA_SESSAO] = self.linhas
        else:
            self.esvaziar()

    def itens(self):
        ids = []
        for linha in self.linhas:
            try:
                ids.append(int(linha["produto"]))
            except (KeyError, TypeError, ValueError):
                continue

        produtos = Produto.objects.in_bulk(ids)
        itens = []
        linhas_validas = []
        for linha in self.linhas:
            try:
                produto_id = int(linha["produto"])
                quantidade = int(linha["qtd"])
            except (KeyError, TypeError, ValueError):
                continue

            sabor = linha.get("sabor", "")
            if not isinstance(sabor, str):
                sabor = ""

            produto = produtos.get(produto_id)
            if produto is not None and cabe_no_carrinho(produto) and quantidade > 0:
                quantidade = min(quantidade, QUANTIDADE_MAXIMA)
                itens.append(
                    {
                        "produto": produto,
                        "qtd": quantidade,
                        "sabor": sabor,
                        "subtotal": produto.preco * quantidade,
                    }
                )
                linhas_validas.append(
                    {"produto": produto_id, "qtd": quantidade, "sabor": sabor}
                )

        if linhas_validas != self.linhas:
            self.linhas = linhas_validas
            if self.linhas:
                self.sessao[CHAVE_DA_SESSAO] = self.linhas
            else:
                self.esvaziar()
        return itens

    def esvaziar(self):
        self.linhas = []
        self.sessao.pop(CHAVE_DA_SESSAO, None)

    def finalizar(self, forms):
        if not forms:
            raise ValueError("Não há itens para finalizar.")
        with transaction.atomic():
            encomenda = forms[0].save()
            for form in forms[1:]:
                form.save(encomenda=encomenda)
        self.esvaziar()
        return encomenda


def soma_dos_itens(itens):
    return sum((item["subtotal"] for item in itens), start=Decimal("0.00"))
