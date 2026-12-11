from django.contrib import admin

from .models import Encomenda, ItemEncomenda


class ItemEncomendaInline(admin.TabularInline):
    model = ItemEncomenda
    extra = 0


@admin.register(Encomenda)
class EncomendaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nome",
        "resumo_produtos",
        "data_entrega",
        "status_entrega",
    )
    list_editable = ("status_entrega",)
    list_filter = ("status_entrega",)
    inlines = (ItemEncomendaInline,)

    @admin.display(description="Produtos")
    def resumo_produtos(self, encomenda):
        return ", ".join(item.produto.nome for item in encomenda.itens.all())
