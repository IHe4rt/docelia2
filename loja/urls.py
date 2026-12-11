# Ajuda: ninguém
from django.urls import path

from . import views

urlpatterns = [
    path("", views.InicioView.as_view(), name="inicio"),
    path("carrinho/", views.CarrinhoView.as_view(), name="carrinho"),
    path("encomenda/", views.EncomendaView.as_view(), name="encomenda"),
    path(
        "pedidos/<int:pk>/repetir/",
        views.RepetirPedidoView.as_view(),
        name="repetir_pedido",
    ),
    path("sobre/", views.SobreView.as_view(), name="sobre"),
    path("pedidos/", views.PedidosView.as_view(), name="pedidos"),
    path("design-system/", views.DesignSystemView.as_view(), name="design_system"),
    path(
        "cookies/responder/",
        views.ResponderCookiesView.as_view(),
        name="responder_cookies",
    ),
]
