(() => {
  const cabecalhosAjax = { "X-Requested-With": "XMLHttpRequest" };

  const mostrarErro = (erro) => {
    if (window.mostrarToast) {
      window.mostrarToast(erro.message, "erro");
    }
  };

  const trocarPainel = (html) => {
    const atual = document.querySelector("#pedidos-painel");
    if (!atual) return;

    const molde = document.createElement("template");
    molde.innerHTML = html.trim();
    const novo = molde.content.querySelector("#pedidos-painel");
    if (novo) atual.replaceWith(novo);
  };

  const enviarFormulario = async (form, submitter) => {
    const botoes = [...form.querySelectorAll('button[type="submit"]')];
    if (submitter && !botoes.includes(submitter)) botoes.push(submitter);
    botoes.forEach((botao) => {
      botao.disabled = true;
    });
    form.setAttribute("aria-busy", "true");

    try {
      const metodo = (form.method || "GET").toUpperCase();
      const opcoes = {
        method: metodo,
        headers: cabecalhosAjax,
        credentials: "same-origin",
      };
      let url = form.action;

      if (metodo === "GET") {
        const parametros = new URLSearchParams(new FormData(form));
        url = new URL(url, window.location.href);
        url.search = parametros.toString();
        url = url.toString();
      } else {
        const dados = new FormData(form);
        if (submitter && submitter.name) {
          dados.set(submitter.name, submitter.value);
        }
        opcoes.body = dados;
      }

      const resposta = await fetch(url, opcoes);
      const resultado = await resposta.json();
      if (!resposta.ok) {
        throw new Error(
          resultado.message || "Não foi possível atualizar os pedidos.",
        );
      }

      if (metodo === "GET") {
        window.history.replaceState(null, "", url);
      }
      if (resultado.html) trocarPainel(resultado.html);
      if (resultado.message && window.mostrarToast) {
        window.mostrarToast(
          resultado.message,
          resultado.message_type === "error" ? "erro" : "sucesso",
        );
      }
    } finally {
      form.removeAttribute("aria-busy");
      botoes.forEach((botao) => {
        botao.disabled = false;
      });
    }
  };

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    if (
      !form.matches("[data-pedidos-filtro], [data-pedidos-status]") ||
      form.getAttribute("aria-busy") === "true"
    ) {
      return;
    }

    event.preventDefault();
    enviarFormulario(form, event.submitter).catch(mostrarErro);
  });
})();
