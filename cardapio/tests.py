from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .choices import Categoria
from .models import Produto


class CardapioViewsTests(TestCase):
    def setUp(self):
        self.bolo_pote = Produto.objects.create(
            nome="Bolo de pote",
            categoria=Categoria.POTE,
            preco="12.00",
        )
        self.bolo_festa = Produto.objects.create(
            nome="Bolo de festa",
            categoria=Categoria.FESTA,
            preco="35.00",
        )
        self.produto_indisponivel = Produto.objects.create(
            nome="Doce indisponível",
            categoria=Categoria.POTE,
            preco="8.00",
            disponivel=False,
        )

    def test_cardapio_filtra_por_categoria_e_disponibilidade(self):
        response = self.client.get(
            reverse("cardapio"), {"categoria": Categoria.POTE}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context["produtos"]),
            [self.bolo_pote],
        )
        self.assertEqual(response.context["categoria"], Categoria.POTE)
        self.assertContains(response, self.bolo_pote.nome)
        self.assertNotContains(response, f"<h3>{self.bolo_festa.nome}</h3>")
        self.assertNotContains(
            response, f"<h3>{self.produto_indisponivel.nome}</h3>"
        )

    def test_botao_adicionar_ao_carrinho_so_aparece_em_produtos_compativeis(self):
        response = self.client.get(reverse("cardapio"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.content.decode().count('name="acao" value="adicionar"'),
            1,
        )
        self.assertContains(response, "cartao__compra")
        self.assertContains(response, "+ Carrinho")
        self.assertContains(response, "Encomendar bolo personalizado")
        self.assertContains(response, "por unidade")

    def test_api_retorna_todos_os_produtos_com_preco_serializado(self):
        response = self.client.get(reverse("api_todos_produtos"))

        self.assertEqual(response.status_code, 200)
        dados = response.json()
        self.assertEqual(dados["qtd_produtos"], 3)
        self.assertEqual(
            {produto["nome"] for produto in dados["produtos"]},
            {
                self.bolo_pote.nome,
                self.bolo_festa.nome,
                self.produto_indisponivel.nome,
            },
        )
        self.assertEqual(
            next(
                produto["preco"]
                for produto in dados["produtos"]
                if produto["id"] == self.bolo_pote.pk
            ),
            "12.00",
        )
        self.assertFalse(
            next(
                produto["disponivel"]
                for produto in dados["produtos"]
                if produto["id"] == self.produto_indisponivel.pk
            )
        )


def imagem_enviada(nome):
    arquivo = BytesIO()
    Image.new("RGB", (1, 1), color="red").save(arquivo, format="PNG")
    return SimpleUploadedFile(nome, arquivo.getvalue(), content_type="image/png")


class ProdutoImagemTests(TestCase):
    def setUp(self):
        self.diretorio_midia = TemporaryDirectory()
        self.addCleanup(self.diretorio_midia.cleanup)
        configuracao_midia = override_settings(
            MEDIA_ROOT=self.diretorio_midia.name,
            MEDIA_URL="/media/",
        )
        configuracao_midia.enable()
        self.addCleanup(configuracao_midia.disable)

    def test_imagem_vai_para_produtos_e_arquivo_anterior_e_removido(self):
        produto = Produto.objects.create(
            nome="Bolo de pote",
            categoria=Categoria.POTE,
            descricao="",
            imagem=imagem_enviada("bolo.png"),
            preco="12.00",
        )
        caminho_anterior = Path(produto.imagem.path)

        self.assertIn("produtos", Path(produto.imagem.name).parts)
        self.assertTrue(caminho_anterior.is_file())

        with self.captureOnCommitCallbacks(execute=True):
            produto.imagem = imagem_enviada("bolo-novo.png")
            produto.save()

        caminho_atual = Path(produto.imagem.path)
        self.assertTrue(caminho_atual.is_file())
        self.assertFalse(caminho_anterior.exists())

        with self.captureOnCommitCallbacks(execute=True):
            produto.delete()

        self.assertFalse(caminho_atual.exists())

    def test_atualizacao_de_outro_campo_preserva_a_imagem(self):
        produto = Produto.objects.create(
            nome="Bolo de pote",
            categoria=Categoria.POTE,
            imagem=imagem_enviada("bolo.png"),
            preco="12.00",
        )
        caminho_imagem = Path(produto.imagem.path)
        produto.imagem = imagem_enviada("imagem-nao-enviada.png")

        with self.captureOnCommitCallbacks(execute=True):
            produto.save(update_fields=["nome"])

        self.assertTrue(caminho_imagem.is_file())
