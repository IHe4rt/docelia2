"""Rotas do projeto (a recepção do prédio).

admin/ e contas/ (login e logout) ficam aqui; o resto vai para os apps, pelo include.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("contas/", include("contas.urls")),
    path("cardapio/", include("cardapio.urls")),
    path("", include("loja.urls")),
]

# Em desenvolvimento (DEBUG=True), o Django serve as imagens enviadas (media/)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
