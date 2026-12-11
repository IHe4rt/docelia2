(() => {
  const chave = "doce-lia-posicao-scroll";
  const urlAtual = `${window.location.pathname}${window.location.search}`;

  window.limparPosicaoScroll = () => {
    sessionStorage.removeItem(chave);
  };

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || form.method.toLowerCase() !== "post") {
      return;
    }

    sessionStorage.setItem(
      chave,
      JSON.stringify({
        url: urlAtual,
        x: window.scrollX,
        y: window.scrollY,
        criado: Date.now(),
      }),
    );
  }, true);

  window.addEventListener("pageshow", () => {
    const salvo = sessionStorage.getItem(chave);
    if (!salvo) return;
    sessionStorage.removeItem(chave);

    try {
      const posicao = JSON.parse(salvo);
      if (posicao.url !== urlAtual || Date.now() - posicao.criado > 30000) return;
      window.requestAnimationFrame(() => {
        window.scrollTo({
          left: posicao.x,
          top: posicao.y,
          behavior: "instant",
        });
      });
    } catch (erro) {
      console.error("Não foi possível restaurar a posição da página.", erro);
    }
  });
})();
