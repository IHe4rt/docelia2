(() => {
  const dialog = document.querySelector("#carrinho-painel");
  const openButton = document.querySelector(".botao-carrinho");
  const closeButton = document.querySelector("[data-carrinho-fechar]");
  const toggleButton = document.querySelector("[data-carrinho-alternar]");
  const content = document.querySelector("#carrinho-painel-conteudo");
  const estadoCarrinho = "doce-lia-carrinho-aberto";
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!dialog || !openButton || !content || typeof dialog.showModal !== "function") return;

  const openPanel = () => {
    if (dialog.open) return;
    sessionStorage.setItem(estadoCarrinho, "sim");
    dialog.showModal();
    document.body.classList.add("carrinho-aberto");
    if (window.gsap && !reduceMotion) {
      window.gsap.fromTo(
        dialog,
        { x: 42, autoAlpha: 0 },
        { x: 0, autoAlpha: 1, duration: 0.32, ease: "power2.out" },
      );
    }
  };

  const closePanel = () => {
    if (!dialog.open) return;
    sessionStorage.removeItem(estadoCarrinho);
    if (window.gsap && !reduceMotion) {
      window.gsap.to(dialog, {
        x: 42,
        autoAlpha: 0,
        duration: 0.2,
        ease: "power2.in",
        onComplete: () => dialog.close(),
      });
    } else {
      dialog.close();
    }
  };

  const showToast = (message, type) => {
    let container = dialog.querySelector(".carrinho-painel__notificacoes");
    if (!container) {
      container = document.createElement("div");
      container.className = "carrinho-painel__notificacoes";
      container.setAttribute("aria-label", "Notificações do carrinho");
      dialog.prepend(container);
    }

    const toast = document.createElement("div");
    toast.className = `toast toast--${type}`;
    toast.setAttribute("role", type === "erro" ? "alert" : "status");
    toast.setAttribute("aria-atomic", "true");

    const text = document.createElement("p");
    text.className = "toast__mensagem";
    text.textContent = message;

    const dismissButton = document.createElement("button");
    dismissButton.className = "toast__fechar";
    dismissButton.type = "button";
    dismissButton.setAttribute("aria-label", "Fechar notificação");
    dismissButton.textContent = "×";
    const progress = document.createElement("span");
    progress.className = "toast__tempo";
    progress.setAttribute("aria-hidden", "true");
    toast.append(text, dismissButton, progress);
    container.append(toast);

    let dismissed = false;
    let clearTimer = () => {};
    const dismiss = () => {
      if (dismissed) return;
      dismissed = true;
      clearTimer();
      if (window.gsap && !reduceMotion) {
        window.gsap.to(toast, {
          autoAlpha: 0,
          x: 32,
          duration: 0.2,
          onComplete: () => toast.remove(),
        });
      } else {
        toast.remove();
      }
    };

    dismissButton.addEventListener("click", dismiss, { once: true });
    if (window.gsap && !reduceMotion) {
      window.gsap.fromTo(
        toast,
        { autoAlpha: 0, x: 24 },
        { autoAlpha: 1, x: 0, duration: 0.25, ease: "power2.out" },
      );
    }
    clearTimer = window.iniciarTemporizadorToast(toast, dismiss);
  };

  openButton.addEventListener("click", (event) => {
    event.preventDefault();
    if (dialog.open) closePanel();
    else openPanel();
  });
  if (closeButton) closeButton.addEventListener("click", closePanel);
  if (toggleButton) toggleButton.addEventListener("click", closePanel);

  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) closePanel();
  });
  dialog.addEventListener("close", () => {
    sessionStorage.removeItem(estadoCarrinho);
    document.body.classList.remove("carrinho-aberto");
    if (window.gsap) window.gsap.set(dialog, { clearProps: "transform,opacity,visibility" });
  });

  document.addEventListener("submit", async (event) => {
    const form = event.target.closest("[data-cart-panel-form]");
    if (!form) return;

    event.preventDefault();
    if (form.getAttribute("aria-busy") === "true") return;
    window.limparPosicaoScroll?.();
    const submitter = event.submitter;
    const focaveis = [...content.querySelectorAll(
      'button, a[href], input:not([type="hidden"]), select, textarea, [tabindex]:not([tabindex="-1"])',
    )];
    const indiceFoco = focaveis.indexOf(document.activeElement);
    const dados = new FormData(form);
    if (submitter && submitter.name) dados.set(submitter.name, submitter.value);

    const botoes = [...form.querySelectorAll('button[type="submit"]')];
    botoes.forEach((botao) => {
      botao.disabled = true;
    });
    form.setAttribute("aria-busy", "true");

    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: dados,
        credentials: "same-origin",
      });
      if (!response.ok) {
        throw new Error("Não foi possível atualizar o carrinho. Tente novamente.");
      }

      const resultado = await response.json();
      content.innerHTML = resultado.html;
      if (indiceFoco >= 0) {
        const novosFocaveis = content.querySelectorAll(
          'button, a[href], input:not([type="hidden"]), select, textarea, [tabindex]:not([tabindex="-1"])',
        );
        novosFocaveis[Math.min(indiceFoco, novosFocaveis.length - 1)]?.focus({
          preventScroll: true,
        });
      }
      document.dispatchEvent(new Event("cart-panel-content-updated"));
      openPanel();
      if (resultado.message) {
        showToast(
          resultado.message,
          resultado.message_type === "error" ? "erro" : "sucesso",
        );
      }
    } catch (error) {
      showToast(error.message, "erro");
    } finally {
      form.removeAttribute("aria-busy");
      botoes.forEach((botao) => {
        botao.disabled = false;
      });
    }
  });

  if (
    new URLSearchParams(window.location.search).get("carrinho") === "aberto" ||
    sessionStorage.getItem(estadoCarrinho) === "sim"
  ) {
    openPanel();
  }
})();
