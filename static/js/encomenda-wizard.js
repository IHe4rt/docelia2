(() => {
  const moeda = new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)",
  ).matches;

  const iniciarEtapas = () => {
    document.querySelectorAll("[data-encomenda-form]").forEach((form) => {
      const campos = form.querySelector("[data-encomenda-campos]");
      if (!campos || campos.dataset.wizardInicializado === "true") return;

      const paineis = [...campos.querySelectorAll("[data-etapa-painel]")];
      const indicadores = [...campos.querySelectorAll("[data-etapa-indicador]")];
      const acoes = form.querySelector("[data-encomenda-finalizar]");
      const resumo = campos.querySelector("[data-resumo-pedido]");
      if (paineis.length !== 3 || !acoes || !resumo) return;

      campos.dataset.wizardInicializado = "true";
      let etapaAtual = paineis.findIndex((painel) =>
        painel.querySelector(".errorlist"),
      );
      if (etapaAtual < 0) {
        etapaAtual = campos.querySelector("[data-erro-geral]") ? 1 : 0;
      }

      const campo = (nome) => form.querySelector(`[name="${nome}"]`);
      const formatar = (valor) => moeda.format(valor);

      const atualizarResumo = () => {
        const produtoSelect = campo("produto");
        const opcaoProduto = produtoSelect?.selectedOptions[0];
        const produto = opcaoProduto?.textContent.split(" · R$")[0] || "";
        const preco = Number(opcaoProduto?.dataset.preco);
        const unidade = opcaoProduto?.dataset.unidade?.toLowerCase() || "";
        const quantidade = Number(campo("quantidade")?.value);
        const kg = Number(campo("kg")?.value);
        const requerPeso = unidade === "kg";
        const subtotalValido =
          Number.isFinite(preco) &&
          Number.isFinite(quantidade) &&
          quantidade > 0 &&
          (!requerPeso || Number.isFinite(kg) && kg > 0);
        const subtotal = subtotalValido
          ? preco * quantidade * (requerPeso ? kg : 1)
          : null;

        const textoItem = resumo.querySelector("[data-resumo-itens]");
        const textoCalculo = resumo.querySelector("[data-resumo-calculo]");
        const textoSubtotal = resumo.querySelector("[data-resumo-subtotal]");
        const textoEntrega = resumo.querySelector("[data-resumo-entrega]");
        const textoTotal = resumo.querySelector("[data-resumo-total]");
        if (textoItem) {
          textoItem.textContent = produto
            ? `${quantidade || 0} × ${produto}${requerPeso && kg ? ` · ${kg} kg` : ""}`
            : "Selecione um produto para ver o resumo.";
        }
        if (textoSubtotal) {
          textoSubtotal.textContent = subtotal === null ? "—" : formatar(subtotal);
        }
        if (textoCalculo) {
          if (subtotal === null) {
            textoCalculo.textContent = requerPeso
              ? "Selecione o peso para calcular."
              : "Informe a quantidade para calcular.";
          } else if (requerPeso) {
            textoCalculo.textContent =
              `${formatar(preco)} / kg × ${kg} kg × ${quantidade}`;
          } else {
            textoCalculo.textContent =
              `${formatar(preco)} / ${unidade} × ${quantidade}`;
          }
        }

        const forma = campo("forma")?.value;
        const opcaoEndereco = form.querySelector("[data-endereco-opcao]:checked");
        const zonaSalva =
          opcaoEndereco && opcaoEndereco.value !== "novo"
            ? opcaoEndereco.dataset.zona
            : "";
        const zona = zonaSalva || campo("zona")?.value || "";
        let taxa = 0;
        if (forma === "entrega") {
          const taxaInformada = campos.getAttribute(`data-taxa-zona-${zona}`);
          taxa =
            zona && taxaInformada !== null
              ? Number(taxaInformada.replace(",", "."))
              : null;
        }

        if (textoEntrega) {
          if (forma !== "entrega") {
            textoEntrega.textContent = "Retirada na loja · sem taxa";
          } else if (taxa === null || !Number.isFinite(taxa)) {
            textoEntrega.textContent = "Selecione uma zona";
          } else {
            textoEntrega.textContent = `Zona ${zona} · ${formatar(taxa)}`;
          }
        }
        if (textoTotal) {
          textoTotal.textContent =
            subtotal === null || taxa === null
              ? "—"
              : formatar(subtotal + taxa);
        }
      };

      const atualizarEtapa = (indice, rolar = true) => {
        etapaAtual = Math.max(0, Math.min(indice, paineis.length - 1));
        paineis.forEach((painel, index) => {
          painel.hidden = index !== etapaAtual;
          const controles = painel.querySelector("[data-etapa-controles]");
          if (controles) controles.hidden = index !== etapaAtual;
        });
        indicadores.forEach((indicador, index) => {
          if (index === etapaAtual) {
            indicador.setAttribute("aria-current", "step");
          } else {
            indicador.removeAttribute("aria-current");
          }
        });
        acoes.hidden = etapaAtual !== paineis.length - 1;
        if (etapaAtual === paineis.length - 1) atualizarResumo();

        if (rolar) {
          paineis[etapaAtual].querySelector("h2")?.scrollIntoView({
            behavior: prefersReducedMotion ? "auto" : "smooth",
            block: "start",
          });
        }
      };

      const validarEtapa = () => {
        form.querySelectorAll("input, select, textarea").forEach((controle) => {
          controle.setCustomValidity("");
        });

        const produto = campo("produto")?.selectedOptions[0];
        const peso = campo("kg");
        if (
          etapaAtual === 0 &&
          produto?.dataset.categoria === "festa" &&
          peso &&
          !peso.value
        ) {
          peso.setCustomValidity("Escolha o peso do bolo de festa.");
        }

        if (etapaAtual === 1 && campo("forma")?.value === "entrega") {
          const opcaoEndereco = form.querySelector("[data-endereco-opcao]:checked");
          const opcoesEndereco = form.querySelector("[data-endereco-opcao]");
          const zonaSalva =
            opcaoEndereco && opcaoEndereco.value !== "novo"
              ? opcaoEndereco.dataset.zona
              : "";
          const zona = campo("zona");
          const endereco = campo("endereco");
          const apelido = campo("apelido_endereco");

          if (opcoesEndereco && !opcaoEndereco) {
            opcoesEndereco.setCustomValidity("Escolha um endereço para a entrega.");
          } else if (!zonaSalva && zona && !zona.value) {
            zona.setCustomValidity("Selecione a zona de entrega.");
          }
          if (
            opcaoEndereco?.value === "novo" &&
            apelido &&
            !apelido.value.trim()
          ) {
            apelido.setCustomValidity("Informe uma identificação para o endereço.");
          }
          if (endereco && !endereco.disabled && !endereco.value.trim()) {
            endereco.setCustomValidity("Informe o endereço de entrega.");
          }
        }

        const painel = paineis[etapaAtual];
        const controles = [
          ...painel.querySelectorAll("input, select, textarea"),
        ].filter((controle) => !controle.disabled && !controle.closest("[hidden]"));
        const invalido = controles.find((controle) => !controle.checkValidity());
        if (!invalido) return true;
        invalido.reportValidity();
        return false;
      };

      form.addEventListener("click", (evento) => {
        const proximo = evento.target.closest("[data-etapa-proxima]");
        if (proximo) {
          if (validarEtapa()) atualizarEtapa(etapaAtual + 1);
          return;
        }
        if (evento.target.closest("[data-etapa-anterior]")) {
          atualizarEtapa(etapaAtual - 1);
        }
      });

      form.addEventListener("input", atualizarResumo);
      form.addEventListener("change", atualizarResumo);
      form.addEventListener("click", (evento) => {
        if (evento.target.closest("[data-endereco-opcao]")) {
          window.setTimeout(atualizarResumo, 0);
        }
      });

      atualizarResumo();
      atualizarEtapa(etapaAtual, false);
    });
  };

  document.addEventListener("DOMContentLoaded", iniciarEtapas, { once: true });
  document.addEventListener("cart-panel-content-updated", iniciarEtapas);
})();
