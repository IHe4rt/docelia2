window.iniciarTemporizadorToast = (toast, dismiss) => {
  const duracao = 5000;
  let restante = duracao;
  let iniciadoEm;
  let timeoutId;
  let pausado = toast.matches(":hover, :focus-within");

  const iniciar = () => {
    iniciadoEm = performance.now();
    timeoutId = window.setTimeout(() => {
      if (!pausado) dismiss();
    }, restante);
  };

  const pausar = () => {
    if (pausado) return;
    pausado = true;
    window.clearTimeout(timeoutId);
    restante = Math.max(0, restante - (performance.now() - iniciadoEm));
  };

  const retomar = () => {
    if (!pausado || toast.matches(":hover, :focus-within")) return;
    pausado = false;
    iniciar();
  };

  const aoPerderFoco = (event) => {
    if (!toast.contains(event.relatedTarget)) retomar();
  };

  toast.style.setProperty("--toast-duracao", `${duracao}ms`);
  toast.addEventListener("mouseenter", pausar);
  toast.addEventListener("mouseleave", retomar);
  toast.addEventListener("focusin", pausar);
  toast.addEventListener("focusout", aoPerderFoco);
  if (!pausado) iniciar();

  return () => {
    window.clearTimeout(timeoutId);
    toast.removeEventListener("mouseenter", pausar);
    toast.removeEventListener("mouseleave", retomar);
    toast.removeEventListener("focusin", pausar);
    toast.removeEventListener("focusout", aoPerderFoco);
  };
};

const ativarToast = (toast) => {
  let dismissed = false;
  let clearTimer = () => {};

  const dismiss = () => {
    if (dismissed) return;
    dismissed = true;
    clearTimer();

    if (window.gsap && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      window.gsap.to(toast, {
        autoAlpha: 0,
        x: 32,
        duration: 0.25,
        ease: "power2.in",
        onComplete: () => toast.remove(),
      });
    } else {
      toast.remove();
    }
  };

  const closeButton = toast.querySelector(".toast__fechar");
  if (closeButton) closeButton.addEventListener("click", dismiss);

  if (window.gsap && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    window.gsap.fromTo(
      toast,
      { autoAlpha: 0, x: 32 },
      { autoAlpha: 1, x: 0, duration: 0.4, ease: "power3.out" },
    );
  }

  clearTimer = window.iniciarTemporizadorToast(toast, dismiss);
};

window.mostrarToast = (mensagem, tipo = "sucesso") => {
  let container = document.querySelector(".toast-container");
  if (!container) {
    container = document.createElement("div");
    container.className = "toast-container";
    container.setAttribute("aria-label", "Notificações");
    document.body.append(container);
  }

  const toast = document.createElement("div");
  toast.className = `toast toast--${tipo}`;
  toast.setAttribute("role", tipo === "erro" ? "alert" : "status");
  toast.setAttribute("aria-atomic", "true");

  const texto = document.createElement("p");
  texto.className = "toast__mensagem";
  texto.textContent = mensagem;

  const botaoFechar = document.createElement("button");
  botaoFechar.className = "toast__fechar";
  botaoFechar.type = "button";
  botaoFechar.setAttribute("aria-label", "Fechar notificação");
  botaoFechar.textContent = "×";

  const progresso = document.createElement("span");
  progresso.className = "toast__tempo";
  progresso.setAttribute("aria-hidden", "true");
  toast.append(texto, botaoFechar, progresso);
  container.append(toast);
  ativarToast(toast);
};

document.querySelectorAll(".toast").forEach(ativarToast);
