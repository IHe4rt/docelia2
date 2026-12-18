(() => {
  const campos = [
    "nome",
    "telefone",
    "data_entrega",
    "kg",
    "forma",
    "opcao_endereco",
    "apelido_endereco",
    "endereco_padrao",
    "zona",
    "endereco",
    "sem_lactose",
  ];

  document.addEventListener("submit", (event) => {
    const form = event.target.closest("[data-preservar-encomenda]");
    if (!form) return;

    const painel = form.closest("#carrinho-painel");
    const checkout = painel
      ? painel.querySelector(".carrinho-painel__checkout")
      : document.querySelector(".carrinho__checkout form");
    if (!checkout) return;

    form.querySelectorAll("[data-encomenda-rascunho]").forEach((campo) => {
      campo.remove();
    });

    campos.forEach((nome) => {
      let controle = checkout.elements.namedItem(nome);
      if (controle instanceof RadioNodeList) {
        controle = checkout.querySelector(`input[name="${nome}"]:checked`);
      }
      if (!controle) return;

      const valor =
        controle.type === "checkbox"
          ? controle.checked
            ? controle.value
            : ""
          : controle.value;
      const campo = document.createElement("input");
      campo.type = "hidden";
      campo.name = nome;
      campo.value = valor;
      campo.dataset.encomendaRascunho = "true";
      form.append(campo);
    });
  });
})();
