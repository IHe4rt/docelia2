(() => {
  const atualizarFormulario = (form) => {
    const opcao = form.querySelector("[data-endereco-opcao]:checked");
    if (!opcao) return;

    const mostrar = opcao.value === "novo";
    form.querySelectorAll("[data-endereco-novo]").forEach((campo) => {
      campo.hidden = !mostrar;
      campo.querySelectorAll("input, select, textarea").forEach((controle) => {
        controle.disabled = !mostrar;
      });
    });

    const padraoSelecionado =
      opcao.dataset.enderecoPadraoOpcao === "true";
    form.querySelectorAll("[data-endereco-card]").forEach((cartao) => {
      cartao.classList.toggle(
        "endereco-opcao--selecionado",
        cartao.contains(opcao),
      );
    });
    const campoPadrao = form.querySelector("[data-endereco-padrao]");
    if (campoPadrao) {
      campoPadrao.hidden = padraoSelecionado;
      const checkbox = campoPadrao.querySelector('input[type="checkbox"]');
      if (checkbox) {
        checkbox.disabled = padraoSelecionado;
        if (padraoSelecionado) checkbox.checked = false;
      }
    }
  };

  const atualizarTodos = () => {
    document.querySelectorAll("form").forEach(atualizarFormulario);
  };

  document.addEventListener("change", (event) => {
    if (event.target.matches("[data-endereco-opcao]")) {
      atualizarFormulario(event.target.closest("form"));
    }
  });
  document.addEventListener("cart-panel-content-updated", atualizarTodos);
  atualizarTodos();
})();
