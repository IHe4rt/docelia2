from django.urls import include, path

from . import views

urlpatterns = [
    path("cadastro/", views.CadastroView.as_view(), name="cadastro"),
    path("minha-conta/", views.MinhaContaView.as_view(), name="minha_conta"),
    path("alterar-senha/", views.MinhaSenhaView.as_view(), name="alterar_senha"),
    path(
        "enderecos/adicionar/",
        views.EnderecoAdicionarView.as_view(),
        name="endereco_adicionar",
    ),
    path(
        "enderecos/<int:pk>/editar/",
        views.EnderecoAtualizarView.as_view(),
        name="endereco_editar",
    ),
    path(
        "enderecos/<int:pk>/remover/",
        views.EnderecoRemoverView.as_view(),
        name="endereco_remover",
    ),
    path("", include("contas.login.urls")),
]
