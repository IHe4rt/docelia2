from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Endereco, Perfil


class CadastroForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    last_name = forms.CharField(label="Sobrenome", max_length=150)
    email = forms.EmailField(label="E-mail")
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

    class Meta:
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")
        labels = {
            "username": "Nome de usuário",
        }

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)

        with transaction.atomic():
            usuario = super().save(commit=True)
            Perfil.objects.create(
                usuario=usuario,
                telefone=self.cleaned_data["telefone"],
            )
        return usuario


class PerfilContaForm(forms.ModelForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    last_name = forms.CharField(label="Sobrenome", max_length=150)
    email = forms.EmailField(label="E-mail")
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

    class Meta:
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")
        labels = {
            "username": "Nome de usuário",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        perfil = Perfil.objects.filter(usuario=self.instance).first()
        if perfil:
            self.initial["telefone"] = perfil.telefone

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)

        with transaction.atomic():
            usuario = super().save(commit=True)
            Perfil.objects.update_or_create(
                usuario=usuario,
                defaults={"telefone": self.cleaned_data["telefone"]},
            )
        return usuario


class EnderecoForm(forms.ModelForm):
    class Meta:
        model = Endereco
        fields = ("apelido", "endereco", "zona", "padrao")
        labels = {
            "apelido": "Nome do endereço",
            "endereco": "Endereço completo",
            "zona": "Região de entrega",
            "padrao": "Definir como endereço padrão",
        }
        widgets = {
            "endereco": forms.TextInput(
                attrs={"placeholder": "Rua, número, bairro e complemento"}
            ),
        }
