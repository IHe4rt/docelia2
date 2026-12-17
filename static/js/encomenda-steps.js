(() => {
  const inicializarEtapas = (form) => {
    const raiz = form.querySelector("[data-encomenda-steps]");
    if (!raiz || raiz.dataset.stepsInitialized) return;
    raiz.dataset.stepsInitialized = "true";

    const etapas = [...raiz.querySelectorAll("[data-encomenda-step]")];
    if (!etapas.length) return;

    raiz.classList.add("encomenda-etapas--ativa");
    const progresso = raiz.querySelector("[data-step-progress]");
    const finalAcoes = form.querySelector("[data-final-actions]");
    const contador = raiz.querySelector("[data-step-counter]");

    const etapaComErro = etapas.find((etapa) =>
      etapa.querySelector(".errorlist, .alerta--erro"),
    );
    let etapaAtual = etapaComErro ? etapas.indexOf(etapaComErro) : 0;

    const atualizarEntrega = () => {
      const entrega = form.querySelector('[name="forma"]')?.value === "entrega";
      form.querySelectorAll("[data-entrega-campo]").forEach((campo) => {
        campo.hidden = !entrega;
        campo.querySelectorAll("input, select, textarea").forEach((controle) => {
          controle.disabled = !entrega;
        });
      });
      if (entrega) {
        form
          .querySelector("[data-endereco-opcao]:checked")
          ?.dispatchEvent(new Event("change", { bubbles: true }));
      }
    };

    const mostrarEtapa = (indice, moverFoco = false) => {
      etapaAtual = Math.max(0, Math.min(indice, etapas.length - 1));
      etapas.forEach((etapa, posicao) => {
        etapa.hidden = posicao !== etapaAtual;
      });
      if (progresso) progresso.hidden = false;
      if (contador) contador.textContent = `Etapa ${etapaAtual + 1} de ${etapas.length}`;
      raiz.querySelectorAll("[data-step-marker]").forEach((marcador) => {
        const ativo = Number(marcador.dataset.stepMarker) === etapaAtual + 1;
        marcador.classList.toggle("encomenda-etapas__marcador--ativo", ativo);
        if (ativo) marcador.setAttribute("aria-current", "step");
        else marcador.removeAttribute("aria-current");
      });
      raiz.querySelectorAll("[data-step-next], [data-step-previous]").forEach((botao) => {
        botao.hidden = false;
      });
      etapas[etapaAtual].querySelectorAll("[data-step-next]").forEach((botao) => {
        botao.hidden = etapaAtual === etapas.length - 1;
      });
      etapas[etapaAtual].querySelectorAll("[data-step-previous]").forEach((botao) => {
        botao.hidden = etapaAtual === 0;
      });
      if (finalAcoes) finalAcoes.hidden = etapaAtual !== etapas.length - 1;
      atualizarEntrega();
      if (moverFoco) {
        etapas[etapaAtual].querySelector("h2")?.focus({ preventScroll: true });
        etapas[etapaAtual].scrollIntoView({
          behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
            ? "auto"
            : "smooth",
          block: "start",
        });
      }
    };

    raiz.addEventListener("click", (evento) => {
      const proximo = evento.target.closest("[data-step-next]");
      if (proximo) {
        const controles = [...etapas[etapaAtual].querySelectorAll(
          "input, select, textarea",
        )].filter((controle) => !controle.disabled && !controle.closest("[hidden]"));
        const invalido = controles.find((controle) => !controle.checkValidity());
        if (invalido) {
          invalido.reportValidity();
          return;
        }
        mostrarEtapa(etapaAtual + 1, true);
        return;
      }

      if (evento.target.closest("[data-step-previous]")) {
        mostrarEtapa(etapaAtual - 1, true);
      }
    });

    form.addEventListener("submit", (evento) => {
      if (etapaAtual < etapas.length - 1) {
        evento.preventDefault();
        evento.stopImmediatePropagation();
        etapas[etapaAtual].querySelector("[data-step-next]")?.click();
      }
    });

    form.addEventListener("change", (evento) => {
      if (evento.target.name === "forma") atualizarEntrega();
    });
    mostrarEtapa(etapaAtual);
  };

  const inicializarTodos = () => {
    document.querySelectorAll("[data-encomenda-form]").forEach(inicializarEtapas);
  };

  document.addEventListener("DOMContentLoaded", inicializarTodos);
  document.addEventListener("cart-panel-content-updated", inicializarTodos);
  inicializarTodos();
})();
