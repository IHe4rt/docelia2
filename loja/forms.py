# Ajuda: guia do professor E17
"""Formulário de encomenda com Django Forms.

A versão dos alunos (rota /encomenda/) lê request.POST à mão e converte
cada texto com ler_data, ler_inteiro e ler_kg. Aqui o Django Form faz essa
conversão sozinho: cada campo diz o tipo, e form.cleaned_data já vem com
date, int e Produto. As regras do kit continuam no conferir.py e no regras.py.
"""
from django import forms
from django.db import transaction

from cardapio.models import Produto

from contas.models import Endereco, Perfil

from .conferir import erros_da_encomenda
from .models import Encomenda, ItemEncomenda

CHAVE_RASCUNHO_ENCOMENDA = "rascunho_encomenda"


class ProdutoComPreco(forms.ModelChoiceField):
    """Mostra 'Bolo de pote · R$ 12,00 / unidade' em cada opção do select."""

    def label_from_instance(self, produto):
        return f"{produto.nome} · {produto.preco_formatado()} / {produto.unidade}"


class ProdutoSelect(forms.Select):
    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )
        produto = getattr(value, "instance", None)
        if produto is not None:
            option["attrs"]["data-preco"] = str(produto.preco)
            option["attrs"]["data-unidade"] = produto.unidade
            option["attrs"]["data-categoria"] = produto.categoria
        return option


class EncomendaForm(forms.Form):
    nome = forms.CharField(
        label="Nome",
        max_length=100,
        help_text="Confira o nome que ficará associado à encomenda.",
        widget=forms.TextInput(attrs={"placeholder": "Cliente Teste"}),
    )
    telefone = forms.CharField(
        label="Telefone",
        max_length=15,
        widget=forms.TextInput(
            attrs={
                "type": "tel",
                "inputmode": "numeric",
                "autocomplete": "tel",
                "maxlength": "15",
                "data-telefone-mask": "true",
                "placeholder": "(00) 00000-0000",
            }
        ),
    )
    data_entrega = forms.DateField(
        label="Data de entrega",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    produto = ProdutoComPreco(
        label="Produto",
        empty_label=None,
        queryset=Produto.objects.filter(disponivel=True).order_by("nome"),
        widget=ProdutoSelect,
    )
    sabor = forms.CharField(
        label="Sabor",
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Chocolate"}),
    )
    quantidade = forms.IntegerField(label="Quantidade", min_value=1, initial=1)
    kg = forms.ChoiceField(
        label="Tamanho (só bolo de festa)",
        choices=ItemEncomenda.TAMANHOS,
        required=False,
    )
    forma = forms.ChoiceField(
        label="Entrega ou retirada",
        choices=Encomenda.FORMAS,
    )
    opcao_endereco = forms.ChoiceField(
        label="Endereço para entrega",
        required=False,
        widget=forms.RadioSelect(attrs={"data-endereco-opcao": "true"}),
    )
    apelido_endereco = forms.CharField(
        label="Identificação do endereço",
        max_length=40,
        required=False,
        initial="Casa",
        widget=forms.TextInput(attrs={"placeholder": "Casa, trabalho..."}),
    )
    endereco_padrao = forms.BooleanField(
        label="Definir como endereço padrão",
        required=False,
    )
    zona = forms.ChoiceField(
        label="Zona (só na entrega)",
        choices=Encomenda.ZONAS,
        required=False,
    )
    endereco = forms.CharField(
        label="Endereço (só na entrega)",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Rua Fictícia, 10"}),
    )
    sem_lactose = forms.BooleanField(label="Sem lactose", required=False)

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = user if getattr(user, "is_authenticated", False) else None
        self.enderecos_salvos = {}

        if self.usuario is None:
            self.fields.pop("opcao_endereco")
            self.fields.pop("apelido_endereco")
            self.fields.pop("endereco_padrao")
            return

        if not self.initial.get("nome"):
            self.initial["nome"] = self.usuario.get_full_name() or self.usuario.username
        perfil = Perfil.objects.filter(usuario=self.usuario).first()
        if perfil and not self.initial.get("telefone"):
            self.initial["telefone"] = perfil.telefone

        enderecos = list(Endereco.objects.filter(usuario=self.usuario))
        self.enderecos_salvos = {str(endereco.pk): endereco for endereco in enderecos}
        endereco_padrao = next(
            (endereco for endereco in enderecos if endereco.padrao),
            None,
        )
        self.endereco_padrao_id = (
            str(endereco_padrao.pk) if endereco_padrao else ""
        )
        escolhas = [
            (
                str(endereco.pk),
                endereco.apelido,
            )
            for endereco in enderecos
        ]
        escolhas.append(("novo", "Adicionar outro endereço"))
        self.fields["opcao_endereco"].choices = escolhas
        self.fields["opcao_endereco"].help_text = (
            "Escolha um endereço salvo ou cadastre outro."
        )

        endereco_inicial = next(
            (endereco for endereco in enderecos if endereco.padrao),
            enderecos[0] if enderecos else None,
        )
        if self.initial.get("opcao_endereco") not in self.enderecos_salvos and (
            self.initial.get("opcao_endereco") != "novo"
        ):
            self.initial["opcao_endereco"] = (
                str(endereco_inicial.pk) if endereco_inicial else "novo"
            )

    def clean(self):
        """Depois que cada campo virou o seu tipo, confere as regras do kit.

        Só roda as regras se os campos passaram: assim o cliente não vê
        a mesma reclamação duas vezes (por exemplo, quantidade 0).
        """
        dados = super().clean()
        produto = dados.get("produto")

        dados_regras = self.data.copy()
        if self.usuario and dados.get("forma") == "entrega":
            opcao = dados.get("opcao_endereco")
            if not opcao:
                self.add_error("opcao_endereco", "Escolha um endereço para a entrega.")
            elif opcao != "novo":
                endereco_salvo = self.enderecos_salvos.get(opcao)
                if endereco_salvo is None:
                    self.add_error(
                        "opcao_endereco",
                        "O endereço selecionado não está disponível.",
                    )
                else:
                    dados["zona"] = endereco_salvo.zona
                    dados["endereco"] = endereco_salvo.endereco
                    dados_regras["zona"] = endereco_salvo.zona
                    dados_regras["endereco"] = endereco_salvo.endereco
            elif not dados.get("apelido_endereco", "").strip():
                self.add_error(
                    "apelido_endereco",
                    "Informe uma identificação para o novo endereço.",
                )

        if produto and not self.errors:
            for erro in erros_da_encomenda(dados_regras, produto):
                self.add_error(None, erro)
        return dados

    def save(self, encomenda=None):
        if not self.is_valid():
            raise ValueError("Não é possível gravar uma encomenda inválida.")

        dados = self.cleaned_data
        with transaction.atomic():
            if encomenda is None:
                if self.usuario:
                    primeiro_nome, _, sobrenome = dados["nome"].strip().partition(" ")
                    self.usuario.first_name = primeiro_nome
                    self.usuario.last_name = sobrenome
                    self.usuario.save(update_fields=("first_name", "last_name"))
                    Perfil.objects.update_or_create(
                        usuario=self.usuario,
                        defaults={"telefone": dados["telefone"]},
                    )

                encomenda = Encomenda.objects.create(
                    usuario=self.usuario,
                    nome=dados["nome"],
                    telefone=dados["telefone"],
                    data_entrega=dados["data_entrega"],
                    forma=dados["forma"],
                    zona=dados["zona"],
                    endereco=dados["endereco"],
                )
                if self.usuario and dados["forma"] == "entrega":
                    endereco_selecionado = self.enderecos_salvos.get(
                        dados.get("opcao_endereco")
                    )
                    if endereco_selecionado:
                        if dados["endereco_padrao"] and not endereco_selecionado.padrao:
                            endereco_selecionado.padrao = True
                            endereco_selecionado.save(update_fields=("padrao",))
                    else:
                        Endereco.objects.create(
                            usuario=self.usuario,
                            apelido=dados["apelido_endereco"].strip(),
                            endereco=dados["endereco"],
                            zona=dados["zona"],
                            padrao=(
                                dados["endereco_padrao"]
                                or not Endereco.objects.filter(
                                    usuario=self.usuario,
                                    padrao=True,
                                ).exists()
                            ),
                        )
            ItemEncomenda.objects.create(
                encomenda=encomenda,
                produto=dados["produto"],
                sabor=dados["sabor"],
                quantidade=dados["quantidade"],
                kg=dados["kg"],
                sem_lactose=dados["sem_lactose"],
            )
        return encomenda
