from .carrinho import Carrinho, soma_dos_itens
from .forms import CHAVE_RASCUNHO_ENCOMENDA, EncomendaForm


def cart_panel(request):
    if getattr(request.resolver_match, "app_name", None) == "admin":
        return {}

    itens = Carrinho(request).itens()
    return {
        "cart_panel_items": itens,
        "cart_panel_total": soma_dos_itens(itens),
        "cart_panel_form": EncomendaForm(
            user=request.user,
            initial=request.session.get(CHAVE_RASCUNHO_ENCOMENDA),
        ),
    }
