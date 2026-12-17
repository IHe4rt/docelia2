from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, TemplateView, UpdateView

from cardapio.choices import Categoria
from loja.models import Encomenda
<<<<<<< Updated upstream
from loja.regras import total_pedido
=======
>>>>>>> Stashed changes

from .forms import CadastroForm, EnderecoForm, PerfilContaForm
from .models import Endereco


class CadastroView(FormView):
    form_class = CadastroForm
    template_name = "contas/cadastro.html"
    success_url = reverse_lazy("inicio")

    def form_valid(self, form):
        usuario = form.save()
        login(self.request, usuario)
        messages.success(self.request, "Conta criada com sucesso. Boas-vindas!")
        return redirect(self.get_success_url())


class MinhaContaView(LoginRequiredMixin, TemplateView):
    template_name = "contas/minha_conta.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["enderecos"] = Endereco.objects.filter(usuario=self.request.user)
<<<<<<< Updated upstream
        pedidos = list(
=======
        pedidos = (
>>>>>>> Stashed changes
            Encomenda.objects.filter(usuario=self.request.user)
            .prefetch_related("itens__produto")
            .order_by("-criado_em", "-pk")
        )
<<<<<<< Updated upstream
        context["pedidos_historico"] = []
        for pedido in pedidos:
            itens = list(pedido.itens.all())
            total = total_pedido(pedido)
            pedido.total_formatado = f"R$ {total:.2f}".replace(".", ",")
            context["pedidos_historico"].append(
                {
                    "pedido": pedido,
                    "repetir_no_carrinho": bool(itens)
                    and all(
                        item.produto.categoria != Categoria.FESTA
                        for item in itens
                    ),
                }
            )
=======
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
>>>>>>> Stashed changes
        context["perfil_form"] = kwargs.get("perfil_form") or PerfilContaForm(
            instance=self.request.user
        )
        return context

    def post(self, request, *args, **kwargs):
        form = PerfilContaForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "target": "perfil-form-conteudo",
                        "html": render_to_string(
                            "contas/partials/_perfil_form.html",
                            {
                                "perfil_form": PerfilContaForm(
                                    instance=request.user
                                )
                            },
                            request=request,
                        ),
                        "message": "Seus dados foram atualizados.",
                        "message_type": "success",
                    }
                )
            messages.success(request, "Seus dados foram atualizados.")
            return redirect("minha_conta")

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "target": "perfil-form-conteudo",
                    "html": render_to_string(
                        "contas/partials/_perfil_form.html",
                        {"perfil_form": form},
                        request=request,
                    ),
                    "message": "Confira os dados informados.",
                    "message_type": "error",
                }
            )
        return self.render_to_response(
            self.get_context_data(perfil_form=form)
        )


class EnderecoAdicionarView(LoginRequiredMixin, FormView):
    form_class = EnderecoForm
    template_name = "contas/endereco_form.html"

    def form_valid(self, form):
        endereco = form.save(commit=False)
        endereco.usuario = self.request.user
        endereco.save()
        messages.success(self.request, "Endereço adicionado.")
        return redirect("minha_conta")


class EnderecoAtualizarView(LoginRequiredMixin, UpdateView):
    form_class = EnderecoForm
    template_name = "contas/endereco_form.html"
    success_url = reverse_lazy("minha_conta")

    def get_queryset(self):
        return Endereco.objects.filter(usuario=self.request.user)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Endereço atualizado.")
        return response


class EnderecoRemoverView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk, *args, **kwargs):
        endereco = get_object_or_404(
            Endereco,
            pk=pk,
            usuario=request.user,
        )
        era_padrao = endereco.padrao
        endereco.delete()
        if era_padrao:
            novo_padrao = Endereco.objects.filter(usuario=request.user).first()
            if novo_padrao:
                novo_padrao.padrao = True
                novo_padrao.save(update_fields=("padrao",))
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "target": "enderecos-conteudo",
                    "html": render_to_string(
                        "contas/partials/_enderecos.html",
                        {
                            "enderecos": Endereco.objects.filter(
                                usuario=request.user
                            )
                        },
                        request=request,
                    ),
                    "message": "Endereço removido.",
                    "message_type": "success",
                }
            )
        messages.success(request, "Endereço removido.")
        return redirect("minha_conta")


class MinhaSenhaView(LoginRequiredMixin, PasswordChangeView):
    template_name = "contas/alterar_senha.html"
    success_url = reverse_lazy("minha_conta")

    def form_valid(self, form):
        messages.success(self.request, "Sua senha foi alterada.")
        return super().form_valid(form)
