# Ajuda: guia do professor E17
from datetime import date
from decimal import Decimal, InvalidOperation

from .regras import data_valida, dias_minimos, epoca_sao_joao

TAMANHOS = (Decimal("1"), Decimal("1.5"), Decimal("2"), Decimal("3"))


def ler_data(texto):
    """Converte '2026-12-20' em date. Devolve None se não der."""
    try:
        return date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def ler_inteiro(texto):
    """Converte '2' em 2. Devolve None se não der."""
    try:
        return int(texto)
    except (TypeError, ValueError):
        return None


def ler_kg(texto):
    """Converte '1,5' ou '1.5' em Decimal. Devolve None se não der."""
    try:
        return Decimal(texto.replace(",", "."))
    except (AttributeError, InvalidOperation):
        return None


def mensagem_da_data(categoria, data):
    """Transforma o False da data_valida numa frase que o cliente entende."""
    if categoria == "sao_joao" and not epoca_sao_joao(data):
        return "Bolo de milho, canjica e pé de moleque: só para maio e junho."
    dias = dias_minimos(categoria, data)
    unidade = "dia" if dias == 1 else "dias"
    return f"Este produto pede {dias} {unidade} de antecedência. Nunca para hoje."


def erros_da_encomenda(dados, produto):
    """Confere a encomenda pelas regras do kit. Lista vazia = aceita.

    dados   = request.POST (tudo chega como texto)
    produto = o Produto do banco escolhido no formulário
    """
    erros = []

    # 1. Data (RN01, RN03, RN07)
    data = ler_data(dados.get("data_entrega"))
    if data is None:
        erros.append("Informe uma data de entrega válida.")
    elif not data_valida(produto.categoria, data, date.today()):
        erros.append(mensagem_da_data(produto.categoria, data))

    # 2. Quantidade: número maior que zero
    quantidade = ler_inteiro(dados.get("quantidade"))
    if quantidade is None or quantidade < 1:
        erros.append("A quantidade precisa ser um número maior que zero.")

    # 3. Bolo de festa: 1, 1,5, 2 ou 3 kg (RN04)
    if produto.categoria == "festa" and ler_kg(dados.get("kg")) not in TAMANHOS:
        erros.append("Bolo de festa: escolha 1, 1,5, 2 ou 3 kg.")

    # 4. Entrega pede zona e endereço; retirada, não (RN06)
    if dados.get("forma") == "entrega":
        if ler_inteiro(dados.get("zona")) not in (1, 2, 3):
            erros.append("Na entrega, escolha a zona (1, 2 ou 3).")
        if not dados.get("endereco", "").strip():
            erros.append("Na entrega, informe o endereço.")

    return erros
