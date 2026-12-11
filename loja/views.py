# Ajuda: guia do professor E17
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import FormView, ListView, TemplateView

from cardapio.choices import Categoria
from cardapio.models import Produto
from contas.models import Endereco

from .carrinho import Carrinho, QUANTIDADE_MAXIMA, soma_dos_itens
from .forms import CHAVE_RASCUNHO_ENCOMENDA, EncomendaForm
from .models import Encomenda
from .regras import total_encomenda

# O cookie de zona legado é removido quando o usuário recusa a preferência.
COOKIE_AVISO = "aviso_cookies"    # a resposta ao aviso: "sim" ou "nao"
COOKIE_ZONA = "zona_preferida"
CAMPOS_RASCUNHO_ENCOMENDA = (
    "nome",
    "telefone",
    "data_entrega",
    "kg",
    "forma",
    "opcao_endereco",
    "apelido_endereco",
    "endereco_padrao",
    "zona",
    "endereco",
    "sem_lactose",
)


def resposta_painel_carrinho(
    request,
    carrinho,
    texto,
    sucesso=True,
    form=None,
    redirecionar_para="carrinho",
):
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        itens = carrinho.itens()
        formulario = form or EncomendaForm(
            user=request.user,
            initial=request.session.get(CHAVE_RASCUNHO_ENCOMENDA),
        )
        contexto = {
            "itens": itens,
            "total": soma_dos_itens(itens),
            "form": formulario,
        }
        conteudo = render_to_string(
            "loja/partials/_carrinho_painel_conteudo.html",
            contexto,
            request=request,
        )
        resposta = {
            "html": conteudo,
            "message": texto,
            "message_type": "success" if sucesso else "error",
        }
        if request.headers.get("X-Cart-Page") == "1":
            resposta["page_html"] = render_to_string(
                "loja/partials/_carrinho_pagina_conteudo.html",
                contexto,
                request=request,
            )
        return JsonResponse(resposta)

    if sucesso:
        messages.success(request, texto)
    else:
        messages.error(request, texto)
    return redirect(redirecionar_para)


def initial_bolo_personalizado(pedido, user):
    itens = list(pedido.itens.select_related("produto"))
    if (
        len(itens) != 1
        or not itens[0].produto.disponivel
        or itens[0].produto.categoria != Categoria.FESTA
    ):
        raise Http404

    item = itens[0]
    initial = {
        "nome": pedido.nome,
        "telefone": pedido.telefone,
        "data_entrega": "",
        "produto": item.produto,
        "sabor": item.sabor,
        "quantidade": item.quantidade,
        "kg": item.kg,
        "forma": pedido.forma,
        "zona": pedido.zona,
        "endereco": pedido.endereco,
        "sem_lactose": item.sem_lactose,
    }
    if pedido.forma == "entrega":
        endereco_salvo = Endereco.objects.filter(
            usuario=user,
            zona=pedido.zona,
            endereco=pedido.endereco,
        ).first()
        if endereco_salvo:
            initial["opcao_endereco"] = str(endereco_salvo.pk)
        else:
            initial["opcao_endereco"] = "novo"
            initial["apelido_endereco"] = "Endereço anterior"
    return initial


class InicioView(TemplateView):
    template_name = "loja/inicio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        destaques = []
        produtos_disponiveis = Produto.objects.filter(disponivel=True)
        for categoria in Categoria.values:
            produto = produtos_disponiveis.filter(categoria=categoria).first()
            if produto is not None:
                destaques.append(produto)
        ids_destaques = [produto.pk for produto in destaques]
        produto_adicional = (
            produtos_disponiveis.filter(categoria=Categoria.POTE, imagem="")
            .exclude(pk__in=ids_destaques)
            .first()
        )
        if produto_adicional is None:
            produto_adicional = (
                produtos_disponiveis.filter(imagem="")
                .exclude(pk__in=ids_destaques)
                .first()
            )
        if produto_adicional is None:
            produto_adicional = produtos_disponiveis.exclude(
                pk__in=ids_destaques
            ).first()
        if produto_adicional is not None:
            destaques.append(produto_adicional)
        context["destaques"] = destaques
        return context


class EncomendaView(FormView):
    """Cria uma encomenda validada pelo formulário Django."""

    form_class = EncomendaForm
    template_name = "loja/encomenda_form.html"
    success_url = reverse_lazy("encomenda")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_pedido_repeticao(self):
        if hasattr(self, "_pedido_repeticao"):
            return self._pedido_repeticao

        self._pedido_repeticao = None
        pedido_id = self.request.GET.get("repetir")
        if not pedido_id:
            return None
        if not self.request.user.is_authenticated:
            raise Http404
        try:
            pedido_id = int(pedido_id)
        except ValueError as erro:
            raise Http404 from erro

        self._pedido_repeticao = get_object_or_404(
            Encomenda,
            pk=pedido_id,
            usuario=self.request.user,
        )
        return self._pedido_repeticao

    def get_initial(self):
        initial = super().get_initial()
        pedido = self.get_pedido_repeticao()
        if pedido:
            initial.update(
                initial_bolo_personalizado(pedido, self.request.user)
            )
            return initial

        try:
            produto_id = int(self.request.GET.get("produto", ""))
        except ValueError:
            return initial

        produto = Produto.objects.filter(
            pk=produto_id,
            categoria=Categoria.FESTA,
            disponivel=True,
        ).first()
        if produto is not None:
            initial["produto"] = produto
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            pedidos = list(
                Encomenda.objects.filter(usuario=self.request.user)
                .prefetch_related("itens__produto")
                .order_by("-criado_em", "-pk")
            )
            context["pedidos_historico"] = [
                {
                    "pedido": pedido,
                    "repetir_no_carrinho": bool(pedido.itens.all())
                    and all(
                        item.produto.categoria != Categoria.FESTA
                        for item in pedido.itens.all()
                    ),
                }
                for pedido in pedidos
            ]
        else:
            context["pedidos_historico"] = ()
        context["mostrar_confirmacao_pedido"] = False
        return context

    def form_valid(self, form):
        if (
            self.get_pedido_repeticao()
            and self.request.POST.get("confirmar_repeticao") != "1"
        ):
            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "confirmation_html": render_to_string(
                            "loja/partials/_confirmacao_pedido.html",
                            request=self.request,
                        ),
                    }
                )
            context = self.get_context_data(form=form)
            context["mostrar_confirmacao_pedido"] = True
            return self.render_to_response(context)
        form.save()
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            context = self.get_context_data(
                form=EncomendaForm(user=self.request.user)
            )
            return JsonResponse(
                {
                    "form_html": render_to_string(
                        "loja/partials/_encomenda_campos_form.html",
                        {"form": context["form"]},
                        request=self.request,
                    ),
                    "history_html": render_to_string(
                        "loja/partials/_historico_encomendas.html",
                        context,
                        request=self.request,
                    ),
                    "message": "Encomenda enviada com sucesso!",
                    "message_type": "success",
                }
            )
        messages.success(self.request, "Encomenda enviada com sucesso!")
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "form_html": render_to_string(
                        "loja/partials/_encomenda_campos_form.html",
                        {"form": form},
                        request=self.request,
                    ),
                    "message": "Confira os dados da encomenda.",
                    "message_type": "error",
                }
            )
        return super().form_invalid(form)


class SobreView(TemplateView):
    template_name = "loja/sobre.html"


class PedidosView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    """Área da Dona Lia: só entra quem fez login."""

    model = Encomenda
    template_name = "loja/pedidos.html"
    context_object_name = "pedidos"
    ordering_choices = {
        "data_desc": ("-criado_em", "-pk"),
        "data_asc": ("criado_em", "pk"),
        "az": ("nome", "pk"),
    }

    def test_func(self):
        return self.request.user.is_staff

    def get_queryset(self):
        pedidos = Encomenda.objects.prefetch_related("itens__produto")
        status = self.request.GET.get("status", "")
        zona = self.request.GET.get("zona", "")
        ordenacao = self.request.GET.get("ordenar", "data_desc")

        status_validos = {valor for valor, _ in Encomenda.STATUS_ENTREGA}
        zonas_validas = {valor for valor, _ in Encomenda.ZONAS if valor}
        if status in status_validos:
            pedidos = pedidos.filter(status_entrega=status)
        if zona in zonas_validas:
            pedidos = pedidos.filter(forma="entrega", zona=zona)
        return pedidos.order_by(*self.ordering_choices.get(ordenacao, ("-criado_em", "-pk")))

    def render_to_response(self, context, **response_kwargs):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "html": render_to_string(
                        "loja/partials/_pedidos_painel.html",
                        context,
                        request=self.request,
                    )
                },
                **response_kwargs,
            )
        return super().render_to_response(context, **response_kwargs)

    def resposta_ajax(self, mensagem, tipo="success", status=200):
        self.object_list = self.get_queryset()
        contexto = self.get_context_data(object_list=self.object_list)
        return JsonResponse(
            {
                "html": render_to_string(
                    "loja/partials/_pedidos_painel.html",
                    contexto,
                    request=self.request,
                ),
                "message": mensagem,
                "message_type": tipo,
            },
            status=status,
        )

    @staticmethod
    def calcular_total(pedido):
        itens = [
            {
                "preco": item.produto.preco,
                "quantidade": item.quantidade,
                "kg": Decimal(item.kg) if item.kg else None,
            }
            for item in pedido.itens.all()
        ]
        zona = int(pedido.zona) if pedido.zona.isdigit() else None
        return total_encomenda(itens, pedido.forma, zona)

    def post(self, request, *args, **kwargs):
        try:
            pedido_id = int(request.POST.get("pedido", ""))
        except (TypeError, ValueError):
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {"message": "Pedido inválido.", "message_type": "error"},
                    status=400,
                )
            messages.error(request, "Pedido inválido.")
            return redirect(request.get_full_path())
        pedido = Encomenda.objects.filter(pk=pedido_id).first()
        if pedido is None:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {"message": "Pedido não encontrado.", "message_type": "error"},
                    status=404,
                )
            raise Http404("Pedido não encontrado.")
        status = request.POST.get("status_entrega", "")
        status_validos = {valor for valor, _ in Encomenda.STATUS_ENTREGA}
        if status not in status_validos:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "message": "O status selecionado não é válido.",
                        "message_type": "error",
                    },
                    status=400,
                )
            messages.error(request, "O status selecionado não é válido.")
        else:
            pedido.status_entrega = status
            pedido.save(update_fields=("status_entrega",))
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return self.resposta_ajax(
                    f"Status do pedido #{pedido.pk} atualizado."
                )
            messages.success(request, f"Status do pedido #{pedido.pk} atualizado.")
        return redirect(request.get_full_path())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pedidos = list(context["pedidos"])
        pedidos_por_id = {pedido.pk: pedido for pedido in pedidos}

        todos_pedidos = Encomenda.objects.prefetch_related("itens__produto")
        total_vendas = Decimal("0.00")
        vendas_por_zona = {
            zona: {"nome": nome.split(" · ")[0], "total": 0, "pedidos": 0}
            for zona, nome in Encomenda.ZONAS
            if zona
        }
        for pedido in todos_pedidos:
            total = self.calcular_total(pedido)
            total_vendas += total
            pedido.total_calculado = total
            if pedido.pk in pedidos_por_id:
                pedidos_por_id[pedido.pk].total_calculado = total
            if pedido.forma == "entrega" and pedido.zona in vendas_por_zona:
                zona = vendas_por_zona[pedido.zona]
                zona["total"] += total
                zona["pedidos"] += 1

        maior_faturamento = max(
            (zona["total"] for zona in vendas_por_zona.values()),
            default=0,
        )
        for zona in vendas_por_zona.values():
            zona["percentual"] = (
                round(zona["total"] / maior_faturamento * 100)
                if maior_faturamento
                else 0
            )
        zonas_com_vendas = [
            item for item in vendas_por_zona.items() if item[1]["pedidos"]
        ]
        zona_lider = max(
            zonas_com_vendas,
            key=lambda item: item[1]["total"],
            default=(None, None),
        )
        context.update(
            {
                "pedidos": pedidos,
                "total_vendas": total_vendas,
                "total_pedidos": Encomenda.objects.count(),
                "vendas_por_zona": list(vendas_por_zona.values()),
                "zona_lider": zona_lider[1]["nome"] if zona_lider[1] else None,
                "status_choices": Encomenda.STATUS_ENTREGA,
                "zona_choices": [
                    (valor, rotulo.split(" · ")[0])
                    for valor, rotulo in Encomenda.ZONAS
                    if valor
                ],
                "ordenar": self.request.GET.get("ordenar", "data_desc"),
                "status_selecionado": self.request.GET.get("status", ""),
                "zona_selecionada": self.request.GET.get("zona", ""),
            }
        )
        return context


class DesignSystemView(TemplateView):
    template_name = "loja/design_system.html"


class CarrinhoView(View):
    template_name = "loja/carrinho.html"

    def resposta_com_mensagem(
        self,
        request,
        carrinho,
        texto,
        sucesso=True,
        form=None,
    ):
        return resposta_painel_carrinho(
            request,
            carrinho,
            texto,
            sucesso=sucesso,
            form=form,
        )

    def get(self, request, *args, **kwargs):
        carrinho = Carrinho(request)
        itens = carrinho.itens()
        return render(
            request,
            self.template_name,
            {
                "itens": itens,
                "total": soma_dos_itens(itens),
                "form": EncomendaForm(
                    user=request.user,
                    initial=request.session.get(CHAVE_RASCUNHO_ENCOMENDA),
                ),
            },
        )

    def post(self, request, *args, **kwargs):
        carrinho = Carrinho(request)
        acao = request.POST.get("acao")
        if any(campo in request.POST for campo in CAMPOS_RASCUNHO_ENCOMENDA):
            request.session[CHAVE_RASCUNHO_ENCOMENDA] = {
                campo: request.POST.get(campo, "")
                for campo in CAMPOS_RASCUNHO_ENCOMENDA
            }

        if acao == "adicionar":
            try:
                produto_id = int(request.POST.get("produto"))
            except (TypeError, ValueError):
                return HttpResponseBadRequest("Produto inválido.")
            produto = get_object_or_404(Produto, pk=produto_id)
            try:
                quantidade = int(request.POST.get("quantidade", "1"))
                carrinho.somar(produto, quantidade)
            except ValueError as erro:
                return self.resposta_com_mensagem(
                    request,
                    carrinho,
                    str(erro),
                    sucesso=False,
                )
            return self.resposta_com_mensagem(
                request,
                carrinho,
                f"{produto.nome} adicionado ao carrinho.",
            )

        if acao == "remover":
            carrinho.remover(request.POST.get("produto"))
            return self.resposta_com_mensagem(
                request,
                carrinho,
                "Produto removido do carrinho.",
            )

        if acao == "atualizar":
            try:
                carrinho.atualizar(
                    request.POST.get("produto"),
                    request.POST.get("quantidade"),
                    request.POST.get("sabor", ""),
                )
            except ValueError as erro:
                return self.resposta_com_mensagem(
                    request,
                    carrinho,
                    str(erro),
                    sucesso=False,
                )
            return self.resposta_com_mensagem(
                request,
                carrinho,
                "Item atualizado.",
            )

        if acao == "esvaziar":
            carrinho.esvaziar()
            return self.resposta_com_mensagem(
                request,
                carrinho,
                "Carrinho esvaziado.",
            )

        if acao == "finalizar":
            itens = carrinho.itens()
            if not itens:
                return self.resposta_com_mensagem(
                    request,
                    carrinho,
                    "Adicione produtos antes de finalizar.",
                    sucesso=False,
                )

            forms = []
            erros = []
            for item in itens:
                dados = request.POST.copy()
                dados["produto"] = str(item["produto"].pk)
                dados["quantidade"] = str(item["qtd"])
                dados["sabor"] = item["sabor"]
                form = EncomendaForm(dados, user=request.user)
                form_valido = form.is_valid()
                if not form_valido and forms:
                    erros.extend(
                        f'{item["produto"].nome}: {erro["message"]}'
                        for erros_do_campo in form.errors.get_json_data().values()
                        for erro in erros_do_campo
                    )
                forms.append(form)

            if any(not form.is_valid() for form in forms):
                form = forms[0]
                for erro in erros:
                    form.add_error(None, erro)
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return self.resposta_com_mensagem(
                        request,
                        carrinho,
                        "Confira os dados da encomenda.",
                        sucesso=False,
                        form=form,
                    )
                return render(
                    request,
                    self.template_name,
                    {"itens": itens, "total": soma_dos_itens(itens), "form": form},
                )

            encomenda = carrinho.finalizar(forms)
            request.session.pop(CHAVE_RASCUNHO_ENCOMENDA, None)
            return self.resposta_com_mensagem(
                request,
                carrinho,
                f"Encomenda #{encomenda.pk} enviada com {len(itens)} "
                f"{'produto' if len(itens) == 1 else 'produtos'}.",
            )

        return HttpResponseBadRequest("Ação de carrinho inválida.")


class RepetirPedidoView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk, *args, **kwargs):
        pedido = get_object_or_404(
            Encomenda.objects.filter(usuario=request.user).prefetch_related(
                "itens__produto"
            ),
            pk=pk,
        )
        itens = list(pedido.itens.select_related("produto"))
        if not itens:
            return resposta_painel_carrinho(
                request,
                Carrinho(request),
                "Este pedido não tem itens para repetir.",
                sucesso=False,
                redirecionar_para="encomenda",
            )

        indisponiveis = [
            item.produto.nome
            for item in itens
            if not item.produto.disponivel
        ]
        if indisponiveis:
            return resposta_painel_carrinho(
                request,
                Carrinho(request),
                "Não foi possível repetir: "
                + ", ".join(indisponiveis)
                + " não está disponível.",
                sucesso=False,
                redirecionar_para="encomenda",
            )

        if len(itens) == 1 and itens[0].produto.categoria == Categoria.FESTA:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                formulario = EncomendaForm(
                    user=request.user,
                    initial=initial_bolo_personalizado(pedido, request.user),
                )
                return JsonResponse(
                    {
                        "form_html": render_to_string(
                            "loja/partials/_encomenda_campos_form.html",
                            {"form": formulario},
                            request=request,
                        ),
                        "repeat_id": pedido.pk,
                        "message": (
                            "O formulário foi preenchido. Escolha uma nova "
                            "data de entrega."
                        ),
                        "message_type": "success",
                    }
                )
            return redirect(
                f"{reverse('encomenda')}?repetir={pedido.pk}"
            )

        if any(item.produto.categoria == Categoria.FESTA for item in itens):
            return resposta_painel_carrinho(
                request,
                Carrinho(request),
                "Este pedido contém itens que precisam ser encomendados "
                "individualmente. O carrinho atual não pode repeti-lo.",
                sucesso=False,
                redirecionar_para="encomenda",
            )

        if len({item.sem_lactose for item in itens}) > 1:
            return resposta_painel_carrinho(
                request,
                Carrinho(request),
                "Este pedido tem opções de lactose diferentes por item e "
                "não pode ser repetido pelo checkout atual.",
                sucesso=False,
                redirecionar_para="encomenda",
            )

        if any(
            item.quantidade < 1 or item.quantidade > QUANTIDADE_MAXIMA
            for item in itens
        ):
            return resposta_painel_carrinho(
                request,
                Carrinho(request),
                "Este pedido tem uma quantidade fora do limite do carrinho "
                f"(1 a {QUANTIDADE_MAXIMA} por produto).",
                sucesso=False,
                redirecionar_para="encomenda",
            )

        carrinho = Carrinho(request)
        if carrinho.itens():
            return resposta_painel_carrinho(
                request,
                carrinho,
                "Finalize ou esvazie seu carrinho antes de repetir outro pedido.",
                sucesso=False,
                redirecionar_para="encomenda",
            )

        for item in itens:
            carrinho.somar(item.produto, item.quantidade)
            carrinho.atualizar(
                item.produto.pk,
                item.quantidade,
                item.sabor,
            )

        rascunho = {
            "nome": pedido.nome,
            "telefone": pedido.telefone,
            "data_entrega": "",
            "kg": "",
            "forma": pedido.forma,
            "zona": pedido.zona,
            "endereco": pedido.endereco,
            "endereco_padrao": "",
            "sem_lactose": "on" if itens[0].sem_lactose else "",
        }
        if pedido.forma == "entrega":
            endereco_salvo = Endereco.objects.filter(
                usuario=request.user,
                zona=pedido.zona,
                endereco=pedido.endereco,
            ).first()
            if endereco_salvo:
                rascunho["opcao_endereco"] = str(endereco_salvo.pk)
                rascunho["apelido_endereco"] = ""
            else:
                rascunho["opcao_endereco"] = "novo"
                rascunho["apelido_endereco"] = "Endereço anterior"

        request.session[CHAVE_RASCUNHO_ENCOMENDA] = rascunho
        return resposta_painel_carrinho(
            request,
            carrinho,
            "Itens do pedido carregados no carrinho. Escolha uma nova data de entrega.",
            redirecionar_para=f"{reverse('encomenda')}?carrinho=aberto",
        )


class ResponderCookiesView(View):
    def post(self, request, *args, **kwargs):
        resposta = request.POST.get("resposta")
        if resposta not in {"sim", "nao"}:
            return HttpResponseBadRequest("Resposta de cookies inválida.")

        proximo = request.POST.get("proximo", "")
        if not url_has_allowed_host_and_scheme(
            proximo,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            proximo = reverse_lazy("inicio")

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            response = JsonResponse(
                {
                    "message": "Sua preferência de cookies foi salva.",
                    "message_type": "success",
                }
            )
        else:
            response = redirect(proximo)
        response.set_cookie(
            COOKIE_AVISO,
            resposta,
            max_age=settings.COOKIE_PREFERENCE_MAX_AGE,
            samesite="Lax",
            secure=request.is_secure(),
            httponly=True,
        )
        if resposta == "nao":
            response.delete_cookie(COOKIE_ZONA, samesite="Lax")
        return response