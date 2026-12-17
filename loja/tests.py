from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cardapio.choices import Categoria
from cardapio.models import Produto
from contas.models import Endereco, Perfil

from .forms import CHAVE_RASCUNHO_ENCOMENDA
from .models import Encomenda, ItemEncomenda


class CookieConsentTests(TestCase):
    def test_aviso_aparece_enquanto_nao_houver_escolha(self):
        response = self.client.get(reverse("inicio"))

        self.assertContains(response, 'action="/cookies/responder/"')
        self.assertContains(response, 'name="resposta" value="sim"')
        self.assertContains(response, 'name="resposta" value="nao"')

    def test_escolha_e_guardada_por_seis_meses(self):
        response = self.client.post(
            reverse("responder_cookies"),
            {"resposta": "sim", "proximo": reverse("sobre")},
        )

        self.assertRedirects(response, reverse("sobre"))
        cookie = response.cookies["aviso_cookies"]
        self.assertEqual(cookie.value, "sim")
        self.assertEqual(
            cookie["max-age"], settings.COOKIE_PREFERENCE_MAX_AGE
        )
        self.assertTrue(cookie["expires"])

    def test_redirecionamento_externo_nao_e_aceito(self):
        response = self.client.post(
            reverse("responder_cookies"),
            {"resposta": "nao", "proximo": "https://exemplo-invalido.test/"},
        )

        self.assertRedirects(response, reverse("inicio"))

    def test_resposta_invalida_retorna_erro(self):
        response = self.client.post(
            reverse("responder_cookies"),
            {"resposta": "talvez", "proximo": reverse("inicio")},
        )

        self.assertEqual(response.status_code, 400)

    def test_preferencia_de_cookies_por_ajax_nao_recarrega_pagina(self):
        response = self.client.post(
            reverse("responder_cookies"),
            {"resposta": "sim", "proximo": reverse("sobre")},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message_type"], "success")
        self.assertNotIn("Location", response.headers)
        self.assertEqual(response.cookies["aviso_cookies"].value, "sim")


class CsrfTokenMetaTests(TestCase):
    def test_base_template_exposes_masked_csrf_token(self):
        response = self.client.get(reverse("inicio"))

        self.assertEqual(response.status_code, 200)
        self.assertRegex(
            response.content.decode(),
            r'<meta name="csrf-token" content="[A-Za-z0-9_-]+">',
        )
        self.assertContains(
            response,
            'class="botao-carrinho" href="/carrinho/" aria-label="Abrir carrinho"',
        )
        self.assertContains(response, '<dialog id="carrinho-painel"')
        self.assertNotContains(response, "Carrinho</a>")
        self.assertIn("csrftoken", response.cookies)
        self.assertEqual(
            response.cookies["csrftoken"]["max-age"],
            settings.CSRF_COOKIE_AGE,
        )


class InicioTests(TestCase):
    def test_destaques_vem_do_banco_e_ignoram_produtos_indisponiveis(self):
        destaque_pote = Produto.objects.create(
            nome="Destaque de pote",
            categoria=Categoria.POTE,
            preco="10.00",
        )
        destaque_festa = Produto.objects.create(
            nome="Destaque de festa",
            categoria=Categoria.FESTA,
            preco="90.00",
        )
        destaque_sao_joao = Produto.objects.create(
            nome="Destaque junino",
            categoria=Categoria.SAO_JOAO,
            preco="25.00",
        )
        destaque_pote_adicional = Produto.objects.create(
            nome="Outro destaque de pote",
            categoria=Categoria.POTE,
            preco="11.00",
        )
        Produto.objects.create(
            nome="Mousse de pote com imagem",
            categoria=Categoria.POTE,
            preco="12.00",
            imagem="produtos/imagem-antiga.jpg",
        )
        Produto.objects.create(
            nome="Produto indisponível",
            categoria=Categoria.POTE,
            preco="5.00",
            disponivel=False,
        )

        response = self.client.get(reverse("inicio"))

        self.assertEqual(
            list(response.context["destaques"]),
            [
                destaque_pote,
                destaque_festa,
                destaque_sao_joao,
                destaque_pote_adicional,
            ],
        )
        self.assertContains(response, "Destaque de pote")
        self.assertContains(response, "Outro destaque de pote")
        self.assertNotContains(response, "Mousse de pote com imagem")
        self.assertNotContains(response, "Produto indisponível")


class EncomendaComFormTests(TestCase):
    def setUp(self):
        self.produto = Produto.objects.create(
            nome="Bolo de pote",
            categoria=Categoria.POTE,
            preco="12.00",
        )

    def test_get_exibe_formulario_vazio(self):
        response = self.client.get(reverse("encomenda"))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_bound)
        self.assertNotContains(response, "Histórico de pedidos")
        self.assertContains(response, 'href="/carrinho/"')
        self.assertContains(response, "Ver carrinho")
        self.assertContains(response, 'data-telefone-mask="true"')
        self.assertContains(response, 'inputmode="numeric"')
        self.assertContains(response, 'data-etapa-painel="1"')
        self.assertContains(response, 'data-etapa-painel="2"')
        self.assertContains(response, 'data-etapa-painel="3"')
        self.assertContains(response, 'data-preco="12.00"')
        self.assertContains(response, "Cálculo dos produtos")
        self.assertEqual(
            set(response.context["form"].fields),
            {
                "nome",
                "telefone",
                "data_entrega",
                "produto",
                "sabor",
                "quantidade",
                "kg",
                "forma",
                "zona",
                "endereco",
                "sem_lactose",
            },
        )

    def test_link_do_bolo_de_festa_preseleciona_produto_no_formulario(self):
        produto_festa = Produto.objects.create(
            nome="Bolo personalizado",
            categoria=Categoria.FESTA,
            preco="95.00",
        )

        response = self.client.get(
            reverse("encomenda"),
            {"produto": produto_festa.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["form"]["produto"].value(),
            produto_festa.pk,
        )

    def test_post_valido_grava_encomenda(self):
        response = self.client.post(
            reverse("encomenda"),
            {
                "nome": "Cliente Teste",
                "telefone": "(00) 00000-0000",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "produto": self.produto.pk,
                "sabor": "Chocolate",
                "quantidade": "2",
                "kg": "",
                "forma": "retirada",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
        )

        self.assertRedirects(response, reverse("encomenda"))
        encomenda = Encomenda.objects.get()
        item = encomenda.itens.get()
        self.assertEqual(item.produto, self.produto)
        self.assertEqual(item.quantidade, 2)
        self.assertIsNotNone(encomenda.criado_em)

<<<<<<< Updated upstream
    def test_post_de_encomenda_por_ajax_mantem_a_pagina_e_atualiza_formulario(self):
=======
    def test_post_de_encomenda_por_ajax_mantem_a_pagina_sem_historico(self):
>>>>>>> Stashed changes
        response = self.client.post(
            reverse("encomenda"),
            {
                "nome": "Cliente Teste",
                "telefone": "(00) 00000-0000",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "produto": self.produto.pk,
                "sabor": "Chocolate",
                "quantidade": "2",
                "kg": "",
                "forma": "retirada",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message_type"], "success")
        self.assertIn("id=\"encomenda-campos\"", response.json()["form_html"])
        self.assertNotIn("history_html", response.json())
        self.assertEqual(Encomenda.objects.count(), 1)

    def test_formulario_de_encomenda_apresenta_etapas_e_navegacao_progressiva(self):
        response = self.client.get(reverse("encomenda"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-encomenda-step')
        self.assertContains(response, "Seus dados")
        self.assertContains(response, "Sua encomenda")
        self.assertContains(response, "Entrega")
        self.assertContains(response, 'data-step-next')
        self.assertContains(response, 'data-final-actions')

    def test_encomenda_invalida_por_ajax_mantem_erros_no_formulario(self):
        response = self.client.post(
            reverse("encomenda"),
            {
                "nome": "Cliente Teste",
                "telefone": "(00) 00000-0000",
                "data_entrega": "",
                "produto": self.produto.pk,
                "sabor": "Chocolate",
                "quantidade": "2",
                "kg": "",
                "forma": "retirada",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message_type"], "error")
        self.assertIn("Este campo é obrigatório.", response.json()["form_html"])
        self.assertIn('aria-invalid="true"', response.json()["form_html"])
        self.assertEqual(Encomenda.objects.count(), 0)

    def test_usuario_logado_usa_endereco_padrao_e_salva_dados_na_conta(self):
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
            first_name="Ana",
            last_name="Cliente",
        )
        Perfil.objects.create(usuario=usuario, telefone="(11) 99999-9999")
        endereco = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="2",
            padrao=True,
        )
        self.client.force_login(usuario)

        resposta = self.client.get(reverse("encomenda"))

        self.assertEqual(resposta.context["form"]["nome"].value(), "Ana Cliente")
        self.assertEqual(
            resposta.context["form"]["telefone"].value(),
            "(11) 99999-9999",
        )
        self.assertEqual(
            resposta.context["form"]["opcao_endereco"].value(),
            str(endereco.pk),
        )
        self.assertContains(resposta, "data-endereco-opcao")
        self.assertContains(resposta, 'data-endereco-padrao-opcao="true"')
        self.assertContains(resposta, 'data-zona="2"')
        self.assertContains(resposta, "Rua das Flores, 10")
        self.assertContains(resposta, 'data-endereco-padrao hidden')

        resposta = self.client.post(
            reverse("encomenda"),
            {
                "nome": "Ana Cliente",
                "telefone": "(11) 99999-9999",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "produto": self.produto.pk,
                "sabor": "Chocolate",
                "quantidade": "1",
                "kg": "",
                "forma": "entrega",
                "opcao_endereco": str(endereco.pk),
                "apelido_endereco": "",
                "endereco_padrao": "",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
        )

        self.assertRedirects(resposta, reverse("encomenda"))
        encomenda = Encomenda.objects.get()
        self.assertEqual(encomenda.usuario, usuario)
        self.assertEqual(encomenda.zona, "2")
        self.assertEqual(encomenda.endereco, endereco.endereco)

    def test_usuario_logado_pode_cadastrar_endereco_novo_na_encomenda(self):
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
        )
        Perfil.objects.create(usuario=usuario, telefone="(11) 99999-9999")
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("encomenda"),
            {
                "nome": "Ana Cliente",
                "telefone": "(11) 99999-9999",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "produto": self.produto.pk,
                "sabor": "",
                "quantidade": "1",
                "kg": "",
                "forma": "entrega",
                "opcao_endereco": "novo",
                "apelido_endereco": "Casa",
                "endereco_padrao": "on",
                "zona": "1",
                "endereco": "Rua das Flores, 10",
                "sem_lactose": "",
            },
        )

        self.assertRedirects(resposta, reverse("encomenda"))
        endereco = Endereco.objects.get(usuario=usuario)
        self.assertTrue(endereco.padrao)
        self.assertEqual(Encomenda.objects.get().endereco, endereco.endereco)

    def test_repetir_bolo_de_festa_pede_confirmacao_antes_de_gravar(self):
        produto_festa = Produto.objects.create(
            nome="Bolo personalizado",
            categoria=Categoria.FESTA,
            preco="95.00",
        )
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
            first_name="Ana",
            last_name="Cliente",
        )
        pedido = Encomenda.objects.create(
            usuario=usuario,
            nome="Ana Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=produto_festa,
            sabor="Chocolate",
            quantidade=3,
            sem_lactose=True,
            kg="1",
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("repetir_pedido", args=(pedido.pk,)),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        url_encomenda = f"{reverse('encomenda')}?repetir={pedido.pk}"
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["repeat_id"], pedido.pk)
        resposta_formulario = self.client.get(url_encomenda)
        formulario = resposta_formulario.context["form"]
        self.assertEqual(formulario["produto"].value(), produto_festa.pk)
        self.assertEqual(formulario["sabor"].value(), "Chocolate")
        self.assertEqual(formulario["quantidade"].value(), 3)
        self.assertEqual(formulario["sem_lactose"].value(), True)
        self.assertEqual(formulario["kg"].value(), "1")
        self.assertFalse(formulario["data_entrega"].value())
        self.assertNotContains(resposta_formulario, "data-cart-panel-form")

        dados_encomenda = {
            "nome": "Ana Cliente",
            "telefone": "(11) 99999-9999",
            "data_entrega": (date.today() + timedelta(days=4)).isoformat(),
            "produto": produto_festa.pk,
            "sabor": "Chocolate",
            "quantidade": "3",
            "kg": "1",
            "forma": "retirada",
            "zona": "",
            "endereco": "",
            "sem_lactose": "on",
        }
        resposta_confirmacao = self.client.post(
            url_encomenda,
            dados_encomenda,
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta_confirmacao.status_code, 200)
        self.assertIn(
            "Confirmar encomenda?",
            resposta_confirmacao.json()["confirmation_html"],
        )
        self.assertEqual(Encomenda.objects.count(), 1)

        dados_encomenda["confirmar_repeticao"] = "1"
        resposta_final = self.client.post(
            url_encomenda,
            dados_encomenda,
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta_final.json()["message_type"], "success")
        self.assertEqual(Encomenda.objects.count(), 2)
        self.assertEqual(
            Encomenda.objects.order_by("-pk").first().itens.get().produto,
            produto_festa,
        )

    def test_repetir_um_pedido_comum_abre_painel_e_carrega_carrinho(self):
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
        )
        endereco = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="2",
        )
        pedido = Encomenda.objects.create(
            usuario=usuario,
            nome="Ana Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="2",
            endereco=endereco.endereco,
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=self.produto,
            sabor="Chocolate",
            quantidade=3,
            sem_lactose=True,
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("repetir_pedido", args=(pedido.pk,)),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message_type"], "success")
        self.assertContains(resposta, self.produto.nome)
        self.assertEqual(
            self.client.session["carrinho"],
            [{"produto": self.produto.pk, "qtd": 3, "sabor": "Chocolate"}],
        )
        rascunho = self.client.session[CHAVE_RASCUNHO_ENCOMENDA]
        self.assertEqual(rascunho["nome"], "Ana Cliente")
        self.assertEqual(rascunho["telefone"], "(11) 99999-9999")
        self.assertEqual(rascunho["forma"], "entrega")
        self.assertEqual(rascunho["opcao_endereco"], str(endereco.pk))
        self.assertEqual(rascunho["zona"], "2")
        self.assertEqual(rascunho["endereco"], "Rua das Flores, 10")
        self.assertEqual(rascunho["sem_lactose"], "on")
        self.assertEqual(rascunho["data_entrega"], "")

    def test_repetir_pedido_com_varios_itens_abre_painel_e_carrega_dados(self):
        outro_produto = Produto.objects.create(
            nome="Outro bolo de pote",
            categoria=Categoria.POTE,
            preco="8.00",
        )
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
        )
        pedido = Encomenda.objects.create(
            usuario=usuario,
            nome="Ana Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=self.produto,
            sabor="Chocolate",
            quantidade=2,
            sem_lactose=True,
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=outro_produto,
            sabor="Baunilha",
            quantidade=1,
            sem_lactose=True,
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("repetir_pedido", args=(pedido.pk,)),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message_type"], "success")
        self.assertEqual(
            self.client.session["carrinho"],
            [
                {"produto": self.produto.pk, "qtd": 2, "sabor": "Chocolate"},
                {"produto": outro_produto.pk, "qtd": 1, "sabor": "Baunilha"},
            ],
        )
        rascunho = self.client.session[CHAVE_RASCUNHO_ENCOMENDA]
        self.assertEqual(rascunho["nome"], "Ana Cliente")
        self.assertEqual(rascunho["telefone"], "(11) 99999-9999")
        self.assertEqual(rascunho["sem_lactose"], "on")
        self.assertEqual(rascunho["data_entrega"], "")

    def test_nao_e_possivel_repetir_pedido_de_outro_usuario(self):
        dono = get_user_model().objects.create_user(
            username="dono",
            password="senha-teste",
        )
        outro_usuario = get_user_model().objects.create_user(
            username="outro",
            password="senha-teste",
        )
        pedido = Encomenda.objects.create(
            usuario=dono,
            nome="Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        self.client.force_login(outro_usuario)

        resposta = self.client.post(
            reverse("repetir_pedido", args=(pedido.pk,))
        )

        self.assertEqual(resposta.status_code, 404)

    def test_repetir_pedido_com_quantidade_fora_do_limite_nao_corta_itens(self):
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
        )
        pedido = Encomenda.objects.create(
            usuario=usuario,
            nome="Ana Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=self.produto,
            quantidade=51,
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("repetir_pedido", args=(pedido.pk,)),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.json()["message_type"], "error")
        self.assertNotIn("carrinho", self.client.session)

    def test_repetir_pedido_com_varios_itens_preserva_carrinho_existente(self):
        outro_produto = Produto.objects.create(
            nome="Outro bolo de pote",
            categoria=Categoria.POTE,
            preco="8.00",
        )
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
        )
        pedido = Encomenda.objects.create(
            usuario=usuario,
            nome="Ana Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=self.produto,
            sabor="Chocolate",
            quantidade=2,
        )
        ItemEncomenda.objects.create(
            encomenda=pedido,
            produto=outro_produto,
            sabor="Baunilha",
            quantidade=1,
        )
        self.client.force_login(usuario)
        self.client.post(
            reverse("carrinho"),
            {
                "acao": "adicionar",
                "produto": outro_produto.pk,
                "quantidade": 4,
            },
        )
        carrinho_existente = self.client.session["carrinho"]

        resposta = self.client.post(
            reverse("repetir_pedido", args=(pedido.pk,)),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message_type"], "error")
        self.assertEqual(self.client.session["carrinho"], carrinho_existente)

    def test_rota_antiga_nao_existe(self):
        response = self.client.get("/encomenda/form/")

        self.assertEqual(response.status_code, 404)


class CarrinhoTests(TestCase):
    def setUp(self):
        self.produto = Produto.objects.create(
            nome="Bolo de pote",
            categoria=Categoria.POTE,
            preco="12.00",
        )
        self.outro_produto = Produto.objects.create(
            nome="Outro bolo de pote",
            categoria=Categoria.POTE,
            preco="8.00",
        )

    def adicionar(self, produto, quantidade):
        return self.client.post(
            reverse("carrinho"),
            {
                "acao": "adicionar",
                "produto": produto.pk,
                "quantidade": quantidade,
            },
        )

    def editar(self, produto, quantidade, sabor):
        return self.client.post(
            reverse("carrinho"),
            {
                "acao": "atualizar",
                "produto": produto.pk,
                "quantidade": quantidade,
                "sabor": sabor,
            },
        )

    def test_adiciona_e_limita_quantidade_por_produto(self):
        self.adicionar(self.produto, "49")
        self.adicionar(self.produto, "10")

        self.assertEqual(
            self.client.session["carrinho"],
            [{"produto": self.produto.pk, "qtd": 50, "sabor": ""}],
        )

    def test_item_do_carrinho_permite_editar_quantidade_e_sabor(self):
        self.adicionar(self.produto, "1")

        response = self.editar(self.produto, "3", "Chocolate")

        self.assertRedirects(response, reverse("carrinho"))
        self.assertEqual(
            self.client.session["carrinho"],
            [{"produto": self.produto.pk, "qtd": 3, "sabor": "Chocolate"}],
        )
        self.assertContains(self.client.get(reverse("carrinho")), 'value="Chocolate"')

    def test_salvar_item_preserva_os_dados_preenchidos_para_encomenda(self):
        self.adicionar(self.produto, "1")
        dados_encomenda = {
            "nome": "Ana Cliente",
            "telefone": "(11) 99999-9999",
            "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
            "kg": "",
            "forma": "retirada",
            "zona": "",
            "endereco": "",
            "sem_lactose": "",
        }

        resposta = self.client.post(
            reverse("carrinho"),
            {
                **dados_encomenda,
                "acao": "atualizar",
                "produto": self.produto.pk,
                "quantidade": "2",
                "sabor": "Chocolate",
            },
        )

        self.assertRedirects(resposta, reverse("carrinho"))
        formulario = self.client.get(reverse("carrinho")).context["form"]
        self.assertEqual(formulario["nome"].value(), "Ana Cliente")
        self.assertEqual(formulario["telefone"].value(), "(11) 99999-9999")
        self.assertEqual(
            formulario["data_entrega"].value(),
            dados_encomenda["data_entrega"],
        )
        self.assertEqual(formulario["forma"].value(), "retirada")

    def test_atualizar_item_no_painel_preserva_dados_do_checkout(self):
        self.adicionar(self.produto, "1")

        resposta = self.client.post(
            reverse("carrinho"),
            {
                "acao": "atualizar",
                "produto": self.produto.pk,
                "quantidade": "2",
                "sabor": "Chocolate",
                "nome": "Ana Cliente",
                "telefone": "(11) 99999-9999",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "kg": "",
                "forma": "retirada",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn('value="Ana Cliente"', resposta.json()["html"])
        self.assertIn('value="(11) 99999-9999"', resposta.json()["html"])

    def test_adicionar_ao_carrinho_exibe_toast_de_confirmacao(self):
        response = self.client.post(
            reverse("carrinho"),
            {
                "acao": "adicionar",
                "produto": self.produto.pk,
                "quantidade": "1",
            },
            follow=True,
        )

        self.assertContains(response, 'class="toast toast--sucesso"')
        self.assertContains(response, f"{self.produto.nome} adicionado ao carrinho.")

    def test_adicao_por_ajax_atualiza_o_conteudo_do_painel(self):
        response = self.client.post(
            reverse("carrinho"),
            {
                "acao": "adicionar",
                "produto": self.produto.pk,
                "quantidade": "1",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            f"{self.produto.nome} adicionado ao carrinho.",
        )
        self.assertIn(self.produto.nome, response.json()["html"])
        self.assertIn('data-telefone-mask="true"', response.json()["html"])
        self.assertIn('inputmode="numeric"', response.json()["html"])

    def test_painel_global_mostra_itens_em_qualquer_pagina(self):
        self.adicionar(self.produto, "2")

        response = self.client.get(reverse("inicio"))

        self.assertContains(response, 'class="carrinho-painel__item"')
        self.assertContains(response, "data-carrinho-alternar")
        self.assertContains(response, self.produto.nome)

    def test_edicao_no_carrinho_da_pagina_atualiza_sem_recarregar(self):
        self.adicionar(self.produto, "1")

        response = self.client.post(
            reverse("carrinho"),
            {
                "acao": "atualizar",
                "produto": self.produto.pk,
                "quantidade": "3",
                "sabor": "Chocolate",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            HTTP_X_CART_PAGE="1",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('value="3"', response.json()["page_html"])
        self.assertIn("id=\"carrinho-conteudo\"", response.json()["page_html"])
        self.assertEqual(
            self.client.session["carrinho"],
            [{"produto": self.produto.pk, "qtd": 3, "sabor": "Chocolate"}],
        )

    def test_checkout_ajax_finaliza_pedido_sem_sair_do_painel(self):
        self.client.post(
            reverse("carrinho"),
            {
                "acao": "adicionar",
                "produto": self.produto.pk,
                "quantidade": "2",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        response = self.client.post(
            reverse("carrinho"),
            {
                "acao": "finalizar",
                "nome": "Cliente Teste",
                "telefone": "(00) 00000-0000",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "kg": "",
                "forma": "retirada",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Encomenda.objects.count(), 1)
        self.assertEqual(Encomenda.objects.get().itens.get().quantidade, 2)
        self.assertIn("Seu carrinho está vazio.", response.json()["html"])
        self.assertNotIn("carrinho", self.client.session)

    def test_botoes_de_finalizar_e_esvaziar_ficam_no_card_do_formulario(self):
        self.adicionar(self.produto, "1")

        response = self.client.get(reverse("carrinho"))

        self.assertContains(response, 'class="cartao carrinho__checkout"')
        self.assertContains(response, "Adicionar mais produtos")
        self.assertContains(response, 'name="acao" value="finalizar"')
        self.assertContains(response, 'name="acao" value="esvaziar"')
        self.assertContains(response, "formnovalidate", count=2)

    def test_checkout_cria_uma_encomenda_com_varios_produtos(self):
        self.adicionar(self.produto, "2")
        self.adicionar(self.outro_produto, "1")
        self.editar(self.produto, "2", "Chocolate")
        self.editar(self.outro_produto, "1", "Baunilha")
        dados = {
            "acao": "finalizar",
            "nome": "Cliente Teste",
            "telefone": "(00) 00000-0000",
            "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
            "kg": "",
            "forma": "retirada",
            "zona": "",
            "endereco": "",
            "sem_lactose": "",
        }

        response = self.client.post(reverse("carrinho"), dados)

        self.assertRedirects(response, reverse("carrinho"))
        encomenda = Encomenda.objects.get()
        self.assertEqual(encomenda.itens.count(), 2)
        self.assertEqual(
            list(
                encomenda.itens.order_by("produto_id").values_list(
                    "produto_id",
                    "quantidade",
                    "sabor",
                )
            ),
            [
                (self.produto.pk, 2, "Chocolate"),
                (self.outro_produto.pk, 1, "Baunilha"),
            ],
        )
        self.assertNotIn("carrinho", self.client.session)

    def test_checkout_logado_usa_endereco_padrao_salvo(self):
        usuario = get_user_model().objects.create_user(
            username="ana",
            password="senha-teste",
            first_name="Ana",
            last_name="Cliente",
        )
        Perfil.objects.create(usuario=usuario, telefone="(11) 99999-9999")
        endereco = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="1",
            padrao=True,
        )
        self.client.force_login(usuario)
        self.adicionar(self.produto, "1")

        resposta_formulario = self.client.get(reverse("carrinho"))
        self.assertContains(resposta_formulario, "Ana Cliente")
        self.assertContains(resposta_formulario, "Rua das Flores, 10")

        resposta = self.client.post(
            reverse("carrinho"),
            {
                "acao": "finalizar",
                "nome": "Ana Cliente",
                "telefone": "(11) 99999-9999",
                "data_entrega": (date.today() + timedelta(days=2)).isoformat(),
                "kg": "",
                "forma": "entrega",
                "opcao_endereco": str(endereco.pk),
                "apelido_endereco": "",
                "endereco_padrao": "",
                "zona": "",
                "endereco": "",
                "sem_lactose": "",
            },
        )

        self.assertRedirects(resposta, reverse("carrinho"))
        encomenda = Encomenda.objects.get()
        self.assertEqual(encomenda.usuario, usuario)
        self.assertEqual(encomenda.zona, "1")
        self.assertEqual(encomenda.endereco, endereco.endereco)
        self.assertNotIn("carrinho", self.client.session)

    def test_checkout_invalido_preserva_carrinho_e_nao_grava_encomendas(self):
        self.adicionar(self.produto, "2")
        dados = {
            "acao": "finalizar",
            "nome": "Cliente Teste",
            "telefone": "(00) 00000-0000",
            "data_entrega": date.today().isoformat(),
            "sabor": "Chocolate",
            "kg": "",
            "forma": "retirada",
            "zona": "",
            "endereco": "",
            "sem_lactose": "",
        }

        response = self.client.post(reverse("carrinho"), dados)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Encomenda.objects.count(), 0)
        self.assertEqual(
            self.client.session["carrinho"],
            [{"produto": self.produto.pk, "qtd": 2, "sabor": ""}],
        )
        self.assertContains(response, "Nunca para hoje")

    def test_produto_de_festa_nao_pode_ser_adicionado(self):
        produto_festa = Produto.objects.create(
            nome="Bolo de festa",
            categoria=Categoria.FESTA,
            preco="90.00",
        )

        response = self.adicionar(produto_festa, "1")

        self.assertRedirects(response, reverse("carrinho"))
        self.assertNotIn("carrinho", self.client.session)
        self.assertContains(self.client.get(reverse("carrinho")), "carrinho está vazio")

    def test_produto_invalido_nao_causa_erro_interno(self):
        response = self.client.post(
            reverse("carrinho"),
            {
                "acao": "adicionar",
                "produto": "abc",
                "quantidade": "1",
            },
        )

        self.assertEqual(response.status_code, 400)


class PedidosTests(TestCase):
    def setUp(self):
        self.produto = Produto.objects.create(
            nome="Bolo de pote",
            categoria=Categoria.POTE,
            preco="12.00",
        )
        user = get_user_model().objects.create_user(username="lia", password="senha-teste")
        user.is_staff = True
        user.save(update_fields=("is_staff",))
        self.client.force_login(user)

    def test_pagina_lista_encomendas_gravadas(self):
        encomenda = Encomenda.objects.create(
            nome="Cliente Teste",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        ItemEncomenda.objects.create(
            encomenda=encomenda,
            produto=self.produto,
            quantidade=2,
        )

        response = self.client.get(reverse("pedidos"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cliente Teste")
        self.assertContains(response, "Bolo de pote")
        self.assertContains(response, "Retirada na loja (sem taxa)")
        self.assertContains(response, "Recebido")
        self.assertContains(response, str(encomenda.pk))
        self.assertEqual(response.content.count(b'<header class="topo">'), 1)
        self.assertEqual(response.content.count(b'<footer class="rodape">'), 1)
        self.assertEqual(encomenda.status_entrega, "recebido")

    def test_usuario_comum_nao_acessa_a_lista_de_pedidos_da_loja(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        self.client.force_login(usuario)

        resposta = self.client.get(reverse("pedidos"))

        self.assertEqual(resposta.status_code, 403)

    def test_painel_calcula_faturamento_total_e_por_zona(self):
        pedido_zona_um = Encomenda.objects.create(
            nome="Cliente Zona Um",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="1",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido_zona_um,
            produto=self.produto,
            quantidade=3,
        )
        pedido_zona_dois = Encomenda.objects.create(
            nome="Cliente Zona Dois",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="2",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido_zona_dois,
            produto=self.produto,
            quantidade=1,
        )

        resposta = self.client.get(reverse("pedidos"))

        self.assertEqual(resposta.context["total_vendas"], Decimal("62.00"))
        self.assertEqual(resposta.context["zona_lider"], "Zona 1")
        self.assertEqual(resposta.context["vendas_por_zona"][0]["total"], Decimal("42.00"))

    def test_filtros_de_pedido_combinam_status_e_zona(self):
        pedido_entregue = Encomenda.objects.create(
            nome="Ana",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="2",
            status_entrega="entregue",
        )
        Encomenda.objects.create(
            nome="Bruna",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="1",
            status_entrega="entregue",
        )
        Encomenda.objects.create(
            nome="Carla",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="2",
            status_entrega="recebido",
        )

        resposta = self.client.get(
            reverse("pedidos"),
            {"status": "entregue", "zona": "2", "ordenar": "az"},
        )

        self.assertEqual(
            [pedido.pk for pedido in resposta.context["pedidos"]],
            [pedido_entregue.pk],
        )

    def test_filtro_ajax_retorna_painel_sem_recarregar_pagina(self):
        Encomenda.objects.create(
            nome="Cliente Entregue",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
            status_entrega="entregue",
        )

        resposta = self.client.get(
            reverse("pedidos"),
            {"status": "entregue"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn('id="pedidos-painel"', resposta.json()["html"])
        self.assertIn("Cliente Entregue", resposta.json()["html"])
        self.assertNotIn('class="topo"', resposta.json()["html"])
        self.assertNotIn('class="rodape"', resposta.json()["html"])

    def test_pedidos_podem_ser_ordenados_por_data_e_cliente(self):
        pedido_recente = Encomenda.objects.create(
            nome="Zoe",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        pedido_antigo = Encomenda.objects.create(
            nome="Ana",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )
        Encomenda.objects.filter(pk=pedido_antigo.pk).update(
            criado_em=timezone.now() - timedelta(days=1)
        )

        por_data_crescente = self.client.get(
            reverse("pedidos"),
            {"ordenar": "data_asc"},
        )
        por_data_decrescente = self.client.get(
            reverse("pedidos"),
            {"ordenar": "data_desc"},
        )
        por_nome = self.client.get(reverse("pedidos"), {"ordenar": "az"})

        self.assertEqual(
            [pedido.pk for pedido in por_data_crescente.context["pedidos"]],
            [pedido_antigo.pk, pedido_recente.pk],
        )
        self.assertEqual(
            [pedido.pk for pedido in por_data_decrescente.context["pedidos"]],
            [pedido_recente.pk, pedido_antigo.pk],
        )
        self.assertEqual(
            [pedido.pk for pedido in por_nome.context["pedidos"]],
            [pedido_antigo.pk, pedido_recente.pk],
        )

    def test_staff_pode_atualizar_status_do_pedido_pelo_painel(self):
        pedido = Encomenda.objects.create(
            nome="Cliente",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )

        resposta = self.client.post(
            reverse("pedidos"),
            {"pedido": pedido.pk, "status_entrega": "em_preparo"},
        )

        self.assertRedirects(resposta, reverse("pedidos"))
        pedido.refresh_from_db()
        self.assertEqual(pedido.status_entrega, "em_preparo")

    def test_staff_atualiza_status_por_ajax_e_recebe_painel_atualizado(self):
        pedido = Encomenda.objects.create(
            nome="Cliente",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )

        resposta = self.client.post(
            reverse("pedidos"),
            {"pedido": pedido.pk, "status_entrega": "entregue"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message_type"], "success")
        self.assertIn('value="entregue" selected', resposta.json()["html"])
        pedido.refresh_from_db()
        self.assertEqual(pedido.status_entrega, "entregue")

    def test_status_invalido_nao_altera_pedido(self):
        pedido = Encomenda.objects.create(
            nome="Cliente",
            telefone="0000000000",
            data_entrega=date.today() + timedelta(days=2),
            forma="retirada",
        )

        self.client.post(
            reverse("pedidos"),
            {"pedido": pedido.pk, "status_entrega": "invalido"},
        )

        pedido.refresh_from_db()
        self.assertEqual(pedido.status_entrega, "recebido")
