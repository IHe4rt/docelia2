(() => {
  const headers = { "X-Requested-With": "XMLHttpRequest" };

  const mostrarMensagem = (resultado) => {
    if (resultado.message && window.mostrarToast) {
      window.mostrarToast(
        resultado.message,
        resultado.message_type === "error" ? "erro" : "sucesso",
      );
    }
  };

  const dadosDoFormulario = (form, submitter) => {
    const dados = new FormData(form);
    if (submitter && submitter.name) {
      dados.set(submitter.name, submitter.value);
    }
    return dados;
  };

  const enviar = async (form, submitter, cabecalhos = {}) => {
    window.limparPosicaoScroll?.();
    const focoAntes = document.activeElement;
    const botoes = [...form.querySelectorAll('button[type="submit"]')];
    if (submitter && !botoes.includes(submitter)) botoes.push(submitter);
    botoes.forEach((botao) => {
      botao.disabled = true;
    });
    form.setAttribute("aria-busy", "true");

    try {
      const resposta = await fetch(form.action, {
        method: form.method || "POST",
        headers: { ...headers, ...cabecalhos },
        body: dadosDoFormulario(form, submitter),
        credentials: "same-origin",
      });
      const resultado = await resposta.json();
      if (!resposta.ok) {
        throw new Error(
          resultado.message || "Não foi possível concluir a ação. Tente novamente.",
        );
      }
      return { ...resultado, focoAntes };
    } finally {
      form.removeAttribute("aria-busy");
      botoes.forEach((botao) => {
        botao.disabled = false;
      });
    }
  };

  const trocarConteudo = (seletor, html, focoAntes = document.activeElement) => {
    const atual = document.querySelector(seletor);
    if (!atual) return null;

    const focaveis = [...atual.querySelectorAll(
      'button, a[href], input:not([type="hidden"]), select, textarea, [tabindex]:not([tabindex="-1"])',
    )];
    const indiceFoco = focaveis.indexOf(focoAntes);
    const molde = document.createElement("template");
    molde.innerHTML = html.trim();
    const novo = molde.content.firstElementChild;
    if (!novo) return null;
    atual.replaceWith(novo);
    if (indiceFoco >= 0) {
      const novosFocaveis = novo.querySelectorAll(
        'button, a[href], input:not([type="hidden"]), select, textarea, [tabindex]:not([tabindex="-1"])',
      );
      novosFocaveis[Math.min(indiceFoco, novosFocaveis.length - 1)]?.focus({
        preventScroll: true,
      });
    }
    document.dispatchEvent(new Event("cart-panel-content-updated"));
    return novo;
  };

  const atualizarConteudoInterno = (seletor, html) => {
    const atual = document.querySelector(seletor);
    if (!atual) return;
    atual.innerHTML = html;
    document.dispatchEvent(new Event("cart-panel-content-updated"));
  };

  const atualizarUrlRepeticao = (id) => {
    const url = new URL(window.location.href);
    url.searchParams.set("repetir", id);
    window.history.replaceState(null, "", url);
    const form = document.querySelector("[data-encomenda-form]");
    if (form) form.action = `${url.pathname}${url.search}`;
  };

  const trazerFormularioEncomendaParaVista = () => {
    const form = document.querySelector("#encomenda-form");
    if (!form) return;
    const limites = form.getBoundingClientRect();
    if (limites.top >= 0 && limites.bottom <= window.innerHeight) return;

    form.scrollIntoView({
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "auto"
        : "smooth",
      block: "start",
    });
  };

  const limparUrlRepeticao = () => {
    const url = new URL(window.location.href);
    if (!url.searchParams.has("repetir")) return;
    url.searchParams.delete("repetir");
    window.history.replaceState(null, "", url);
    const form = document.querySelector("[data-encomenda-form]");
    if (form) form.action = `${url.pathname}${url.search}`;
  };

  const processarEncomenda = async (form, submitter) => {
    const resultado = await enviar(form, submitter);

    if (resultado.form_html) {
      trocarConteudo("#encomenda-campos", resultado.form_html, resultado.focoAntes);
      const host = document.querySelector("#confirmacao-pedido-host");
      if (host) host.replaceChildren();
    }
    if (resultado.history_html) {
      trocarConteudo(
        "#historico-pedidos-conteudo",
        resultado.history_html,
        resultado.focoAntes,
      );
    }
    if (resultado.confirmation_html) {
      const host = document.querySelector("#confirmacao-pedido-host");
      if (host) {
        host.innerHTML = resultado.confirmation_html;
        const dialog = host.querySelector(".confirmacao-pedido");
        if (dialog && typeof dialog.showModal === "function") {
          if (dialog.open) dialog.close();
          dialog.showModal();
        }
      }
    }
    if (resultado.repeat_id) {
      atualizarUrlRepeticao(resultado.repeat_id);
      trazerFormularioEncomendaParaVista();
    }
    if (resultado.message_type === "success" && resultado.history_html) {
      limparUrlRepeticao();
      document
        .querySelector('#encomenda-form button[type="submit"]')
        ?.focus({ preventScroll: true });
    }
    mostrarMensagem(resultado);
  };

  const processarRepeticaoPersonalizada = async (form, submitter) => {
    const resultado = await enviar(form, submitter);
    if (resultado.form_html) {
      trocarConteudo("#encomenda-campos", resultado.form_html, resultado.focoAntes);
      if (resultado.repeat_id) {
        atualizarUrlRepeticao(resultado.repeat_id);
        trazerFormularioEncomendaParaVista();
      }
    }
    mostrarMensagem(resultado);
  };

  const processarCarrinhoPagina = async (form, submitter) => {
    const resultado = await enviar(form, submitter, { "X-Cart-Page": "1" });
    if (resultado.page_html) {
      trocarConteudo("#carrinho-conteudo", resultado.page_html, resultado.focoAntes);
    }
    if (resultado.html) {
      atualizarConteudoInterno("#carrinho-painel-conteudo", resultado.html);
    }
    mostrarMensagem(resultado);
  };

  const processarFormularioConta = async (form, submitter) => {
    const resultado = await enviar(form, submitter);
    if (resultado.target && resultado.html) {
      trocarConteudo(`#${resultado.target}`, resultado.html, resultado.focoAntes);
    }
    mostrarMensagem(resultado);
  };

  const processarConsentimento = async (form, submitter) => {
    const resultado = await enviar(form, submitter);
    const aviso = document.querySelector(".aviso-cookies");
    if (aviso) {
      aviso.classList.add("aviso-cookies--fechando");
      window.setTimeout(() => aviso.remove(), 260);
    }
    mostrarMensagem(resultado);
  };

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;

    let acao;
    if (form.matches("[data-encomenda-form]")) {
      acao = processarEncomenda;
    } else if (form.matches("[data-repeat-party]")) {
      acao = processarRepeticaoPersonalizada;
    } else if (form.matches("[data-cart-page-form]")) {
      acao = processarCarrinhoPagina;
    } else if (form.matches("[data-async-account-form]")) {
      acao = processarFormularioConta;
    } else if (form.matches("[data-cookie-consent]")) {
      acao = processarConsentimento;
    }
    if (!acao) return;

    event.preventDefault();
    if (form.getAttribute("aria-busy") === "true") return;
    acao(form, event.submitter).catch((erro) => {
      if (window.mostrarToast) window.mostrarToast(erro.message, "erro");
    });
  });
})();
