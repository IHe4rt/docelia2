# Ajuda: ninguém
# catalogo.py · o cardápio como lista Python (Encontro 11)
# No Encontro 15, a view deixa de ler esta lista e passa a ler o banco (o model Produto).
# Troque os produtos de exemplo pelos 5 produtos do kit da Dona Lia.
from decimal import Decimal

CATEGORIAS = [("pote", "Bolo de pote"), ("festa", "Bolo de festa"), ("sao_joao", "São João")]
ZONAS = [("retirada", "Retirada na loja (sem taxa)", Decimal("0.00")), ("1", "Entrega · zona 1", Decimal("6.00")),
         ("2", "Entrega · zona 2", Decimal("8.00")), ("3", "Entrega · zona 3", Decimal("10.00"))]


class Produto:
    def __init__(self, nome, categoria, sabores, preco, unidade, so_sao_joao=False, disponivel=True):
        self.nome = nome
        self.categoria = categoria      # "pote", "festa" ou "sao_joao"
        self.sabores = sabores
        self.preco = Decimal(preco)
        self.unidade = unidade
        self.so_sao_joao = so_sao_joao
        self.disponivel = disponivel

    def preco_formatado(self):
        return f"R$ {self.preco:.2f}".replace(".", ",")

    def nome_categoria(self):
        return dict(CATEGORIAS).get(self.categoria, self.categoria)

    def imagem(self):
        return f"img/{self.categoria}.svg"

    def __str__(self):
        return self.nome


PRODUTOS = [
    Produto("Bolo de pote", "pote", "Chocolate, ninho com morango, prestígio", "9.00", "unidade"),
    Produto("Bolo de festa", "festa", "Chocolate, ninho, abacaxi com coco", "90.00", "kg"),
    Produto("Bolo de milho", "sao_joao", "Tradicional", "25.00", "unidade", so_sao_joao=True),
    Produto("Canjica", "sao_joao", "Com canela", "12.00", "pote de 500 ml", so_sao_joao=True),
    Produto("Pé de moleque", "sao_joao", "Amendoim", "3.50", "unidade", so_sao_joao=True, disponivel=False),
]
