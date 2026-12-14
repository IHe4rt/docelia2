# Ajuda: guia do professor E17
# As regras do kit (Encontro 06), sem assert e sem print: só Python, sem Django.
from decimal import Decimal

TAXAS = {1: Decimal("6.00"), 2: Decimal("8.00"), 3: Decimal("10.00")}


def epoca_sao_joao(data):
    """RN03: maio e junho são a época de São João."""
    return data.month in (5, 6)


def dias_minimos(categoria, data_entrega):
    """RN01 e RN07: festa pede 3 dias (5 em maio e junho); o resto, 1 (nunca hoje)."""
    if categoria == "festa":
        if epoca_sao_joao(data_entrega):
            return 5
        return 3
    return 1


def data_valida(categoria, data_entrega, hoje):
    """True se a data respeita as regras do kit. O hoje é parâmetro: quem chama decide."""
    if categoria == "sao_joao" and not epoca_sao_joao(data_entrega):
        return False
    return (data_entrega - hoje).days >= dias_minimos(categoria, data_entrega)


def taxa_entrega(forma, zona):
    """RN06: retirada não paga; entrega paga pela zona (1, 2 ou 3, como número)."""
    if forma == "retirada":
        return Decimal("0.00")
    return TAXAS.get(zona, Decimal("0.00"))


def preco_item(preco, quantidade, kg=None):
    if kg is None:
        return preco * quantidade
    return preco * kg * quantidade


def total_encomenda(itens, forma, zona):
    total = taxa_entrega(forma, zona)
    for item in itens:
        total = total + preco_item(item["preco"], item["quantidade"], item["kg"])
    return total


def total_pedido(pedido):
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
