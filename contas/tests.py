from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cardapio.choices import Categoria
from cardapio.models import Produto
from loja.models import Encomenda, ItemEncomenda

from .models import Endereco, Perfil


class CadastroTests(TestCase):
    def test_cadastro_cria_usuario_perfil_e_inicia_sessao(self):
        response = self.client.post(
            reverse("cadastro"),
            {
                "username": "cliente",
                "first_name": "Ana",
                "last_name": "Cliente",
                "email": "ana@example.test",
                "telefone": "(11) 99999-9999",
                "password1": "Doce-Lia-Conta-2026!",
                "password2": "Doce-Lia-Conta-2026!",
            },
        )

        self.assertRedirects(response, reverse("inicio"))
        usuario = get_user_model().objects.get(username="cliente")
        self.assertEqual(usuario.get_full_name(), "Ana Cliente")
        self.assertEqual(usuario.email, "ana@example.test")
        self.assertTrue(self.client.session.get("_auth_user_id"))
        self.assertEqual(
            Perfil.objects.get(usuario=usuario).telefone,
            "(11) 99999-9999",
        )

    def test_conta_exige_login_e_lista_enderecos_do_usuario(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        endereco = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="1",
        )

        resposta_anonima = self.client.get(reverse("minha_conta"))
        self.assertRedirects(
            resposta_anonima,
            f"{reverse('login')}?next={reverse('minha_conta')}",
        )

        self.client.force_login(usuario)
        resposta_conta = self.client.get(reverse("minha_conta"))

        self.assertEqual(resposta_conta.status_code, 200)
        self.assertContains(resposta_conta, endereco.endereco)
        self.assertContains(resposta_conta, "Padrão")
        self.assertContains(resposta_conta, "Histórico de pedidos")
<<<<<<< Updated upstream

    def test_historico_da_conta_lista_pedidos_proprios_com_total_e_sem_expor_outros(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        outro_usuario = get_user_model().objects.create_user(
            username="outro",
            password="senha-teste",
        )
        produto = Produto.objects.create(
            nome="Bolo do histórico",
            categoria=Categoria.POTE,
            preco="12.00",
        )
        pedido_proprio = Encomenda.objects.create(
            usuario=usuario,
            nome="Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="2",
            endereco="Rua das Flores, 10",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido_proprio,
            produto=produto,
            quantidade=2,
        )
        pedido_alheio = Encomenda.objects.create(
            usuario=outro_usuario,
            nome="Pedido alheio",
            telefone="(11) 98888-8888",
            data_entrega=date.today() + timedelta(days=3),
            forma="retirada",
        )
        self.client.force_login(usuario)

        resposta = self.client.get(reverse("minha_conta"))

        self.assertContains(resposta, f"Pedido #{pedido_proprio.pk}")
        self.assertContains(resposta, "Bolo do histórico")
        self.assertContains(resposta, "Zona 2")
        self.assertContains(resposta, "R$ 32,00")
        self.assertContains(
            resposta,
            reverse("repetir_pedido", args=(pedido_proprio.pk,)),
        )
        self.assertNotContains(resposta, f"Pedido #{pedido_alheio.pk}")
=======
>>>>>>> Stashed changes

    def test_usuario_edita_nome_de_usuario_e_telefone(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
            first_name="Ana",
            last_name="Antiga",
            email="ana@example.test",
        )
        Perfil.objects.create(usuario=usuario, telefone="(11) 99999-9999")
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("minha_conta"),
            {
                "acao": "perfil",
                "username": "ana-cliente",
                "first_name": "Ana",
                "last_name": "Nova",
                "email": "ana.nova@example.test",
                "telefone": "(21) 98888-7777",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message_type"], "success")
        self.assertIn("ana-cliente", resposta.json()["html"])
        usuario.refresh_from_db()
        self.assertEqual(usuario.username, "ana-cliente")
        self.assertEqual(usuario.get_full_name(), "Ana Nova")
        self.assertEqual(usuario.email, "ana.nova@example.test")
        self.assertEqual(
            Perfil.objects.get(usuario=usuario).telefone,
            "(21) 98888-7777",
        )

    def test_remover_endereco_por_ajax_atualiza_lista_sem_recarregar(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        endereco = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="1",
            padrao=True,
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("endereco_remover", args=(endereco.pk,)),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message_type"], "success")
        self.assertNotIn("Rua das Flores, 10", resposta.json()["html"])
        self.assertFalse(Endereco.objects.filter(pk=endereco.pk).exists())

    def test_usuario_altera_senha_sem_perder_a_sessao(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="Senha-antiga-2026!",
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("alterar_senha"),
            {
                "old_password": "Senha-antiga-2026!",
                "new_password1": "Senha-nova-segura-2026!",
                "new_password2": "Senha-nova-segura-2026!",
            },
        )

        self.assertRedirects(resposta, reverse("minha_conta"))
        usuario.refresh_from_db()
        self.assertTrue(usuario.check_password("Senha-nova-segura-2026!"))
        self.assertEqual(self.client.get(reverse("minha_conta")).status_code, 200)

    def test_usuario_adiciona_endereco_pela_pagina_da_conta(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        self.client.force_login(usuario)

        resposta = self.client.post(
            reverse("endereco_adicionar"),
            {
                "apelido": "Casa",
                "endereco": "Rua das Flores, 10",
                "zona": "1",
                "padrao": "",
            },
        )

        self.assertRedirects(resposta, reverse("minha_conta"))
        endereco = Endereco.objects.get(usuario=usuario)
        self.assertEqual(endereco.endereco, "Rua das Flores, 10")
        self.assertTrue(endereco.padrao)

    def test_usuario_adiciona_edita_e_remove_endereco_proprio(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        endereco_padrao = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="1",
            padrao=True,
        )
        endereco_trabalho = Endereco.objects.create(
            usuario=usuario,
            apelido="Trabalho",
            endereco="Rua do Sol, 20",
            zona="2",
        )
        outro_usuario = get_user_model().objects.create_user(
            username="outro",
            password="senha-teste",
        )
        endereco_alheio = Endereco.objects.create(
            usuario=outro_usuario,
            apelido="Outro",
            endereco="Rua Alheia, 30",
            zona="3",
        )
        self.client.force_login(usuario)

        resposta_edicao = self.client.post(
            reverse("endereco_editar", args=(endereco_trabalho.pk,)),
            {
                "apelido": "Escritório",
                "endereco": "Rua do Sol, 200",
                "zona": "3",
                "padrao": "on",
            },
        )

        self.assertRedirects(resposta_edicao, reverse("minha_conta"))
        endereco_padrao.refresh_from_db()
        endereco_trabalho.refresh_from_db()
        self.assertFalse(endereco_padrao.padrao)
        self.assertEqual(endereco_trabalho.apelido, "Escritório")
        self.assertEqual(endereco_trabalho.zona, "3")
        self.assertTrue(endereco_trabalho.padrao)

        resposta_remocao = self.client.post(
            reverse("endereco_remover", args=(endereco_trabalho.pk,))
        )
        self.assertRedirects(resposta_remocao, reverse("minha_conta"))
        endereco_padrao.refresh_from_db()
        self.assertTrue(endereco_padrao.padrao)

        resposta_alheia = self.client.post(
            reverse("endereco_remover", args=(endereco_alheio.pk,))
        )
        self.assertEqual(resposta_alheia.status_code, 404)
        self.assertEqual(
            self.client.get(
                reverse("endereco_editar", args=(endereco_alheio.pk,))
            ).status_code,
            404,
        )

<<<<<<< Updated upstream
    def test_historico_mostra_pedidos_proprios_na_conta_com_total(self):
=======
    def test_historico_na_conta_mostra_somente_pedidos_do_usuario_logado(self):
>>>>>>> Stashed changes
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        outro_usuario = get_user_model().objects.create_user(
            username="outro",
            password="senha-teste",
        )
        produto = Produto.objects.create(
            nome="Bolo do histórico",
            categoria=Categoria.FESTA,
            preco="12.00",
        )
        pedido_proprio = Encomenda.objects.create(
            usuario=usuario,
            nome="Cliente",
            telefone="(11) 99999-9999",
            data_entrega=date.today() + timedelta(days=2),
            forma="entrega",
            zona="2",
            endereco="Rua das Flores, 10",
        )
        ItemEncomenda.objects.create(
            encomenda=pedido_proprio,
            produto=produto,
            quantidade=2,
        )
        pedido_alheio = Encomenda.objects.create(
            usuario=outro_usuario,
            nome="Pedido alheio",
            telefone="(11) 98888-8888",
            data_entrega=date.today() + timedelta(days=3),
            forma="retirada",
        )
        self.client.force_login(usuario)

<<<<<<< Updated upstream
        resposta_encomenda = self.client.get(reverse("encomenda"))
        resposta_conta = self.client.get(reverse("minha_conta"))
=======
        resposta = self.client.get(reverse("minha_conta"))
>>>>>>> Stashed changes

        self.assertNotContains(resposta_encomenda, "Histórico de pedidos")
        self.assertContains(resposta_conta, f"Pedido #{pedido_proprio.pk}")
        self.assertContains(resposta_conta, "Bolo do histórico")
        self.assertContains(resposta_conta, "Zona 2")
        self.assertContains(resposta_conta, "R$ 32,00")
        self.assertContains(
            resposta_conta,
            reverse("repetir_pedido", args=(pedido_proprio.pk,)),
        )
<<<<<<< Updated upstream
        self.assertContains(resposta_conta, "data-cart-panel-form")
        self.assertNotContains(resposta_conta, f"Pedido #{pedido_alheio.pk}")
=======
        self.assertNotContains(resposta, "data-repeat-party")
        self.assertNotContains(resposta, f"Pedido #{pedido_alheio.pk}")
        resposta_encomenda = self.client.get(reverse("encomenda"))
        self.assertNotContains(resposta_encomenda, "Histórico de pedidos")
>>>>>>> Stashed changes

    def test_cada_usuario_tem_no_maximo_um_endereco_padrao(self):
        usuario = get_user_model().objects.create_user(
            username="cliente",
            password="senha-teste",
        )
        primeiro = Endereco.objects.create(
            usuario=usuario,
            apelido="Casa",
            endereco="Rua das Flores, 10",
            zona="1",
            padrao=True,
        )
        segundo = Endereco.objects.create(
            usuario=usuario,
            apelido="Trabalho",
            endereco="Rua do Sol, 20",
            zona="2",
            padrao=True,
        )

        primeiro.refresh_from_db()
        self.assertFalse(primeiro.padrao)
        self.assertTrue(segundo.padrao)
