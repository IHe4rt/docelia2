(() => {
  const gsap = window.gsap;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!gsap || reduceMotion) return;

  const cartButton = document.querySelector(".botao-carrinho");
  if (cartButton) {
    const cartIcon = cartButton.querySelector("svg");
    const cartHover = gsap.timeline({ paused: true })
      .to(cartButton, { scale: 1.08, duration: 0.2, ease: "power2.out" })
      .to(cartIcon, { rotation: -10, duration: 0.12, yoyo: true, repeat: 1 }, 0);

    gsap.fromTo(
      cartButton,
      { autoAlpha: 0, y: 20, scale: 0.7 },
      { autoAlpha: 1, y: 0, scale: 1, duration: 0.65, delay: 0.2, ease: "back.out(1.7)" },
    );

    cartButton.addEventListener("mouseenter", () => cartHover.play());
    cartButton.addEventListener("mouseleave", () => cartHover.reverse());
    cartButton.addEventListener("focus", () => cartHover.play());
    cartButton.addEventListener("blur", () => cartHover.reverse());
  }

  const selectors = [
    ".topo .container > *",
    ".hero .container > *",
    "main .secao .container > :not(.grade)",
    ".grade > .cartao",
    ".amostra > .cor",
    ".rodape .container > *",
  ].join(", ");
  const elements = [...new Set(document.querySelectorAll(selectors))];

  const reveal = (element, delay) => {
    gsap.fromTo(
      element,
      { autoAlpha: 0, y: 18 },
      {
        autoAlpha: 1,
        y: 0,
        duration: 0.55,
        delay,
        ease: "power2.out",
        clearProps: "opacity,visibility,transform",
      },
    );
  };

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry, index) => {
          if (!entry.isIntersecting) return;
          observer.unobserve(entry.target);
          reveal(entry.target, index * 0.06);
        });
      },
      { rootMargin: "0px 0px -8% 0px" },
    );

    elements.forEach((element) => observer.observe(element));
  } else {
    elements.forEach((element, index) => reveal(element, index * 0.06));
  }

  if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    document.querySelectorAll(".btn, .cartao").forEach((element) => {
      const scale = element.classList.contains("btn") ? 1.035 : 1.015;

      element.addEventListener("mouseenter", () => {
        gsap.to(element, { scale, duration: 0.2, ease: "power2.out", overwrite: "auto" });
      });
      element.addEventListener("mouseleave", () => {
        gsap.to(element, { scale: 1, duration: 0.2, ease: "power2.out", overwrite: "auto" });
      });
    });

    document.querySelectorAll("[data-perspectiva]").forEach((element) => {
      element.addEventListener("mousemove", (event) => {
        const bounds = element.getBoundingClientRect();
        const x = (event.clientX - bounds.left) / bounds.width - 0.5;
        const y = (event.clientY - bounds.top) / bounds.height - 0.5;

        element.style.setProperty("--rotacao-x", `${-y * 10}deg`);
        element.style.setProperty("--rotacao-y", `${x * 12}deg`);
        element.style.setProperty("--deslocamento-x", `${x * 8}px`);
        element.style.setProperty("--deslocamento-y", `${y * 8}px`);
      });

      element.addEventListener("mouseleave", () => {
        element.style.setProperty("--rotacao-x", "0deg");
        element.style.setProperty("--rotacao-y", "0deg");
        element.style.setProperty("--deslocamento-x", "0px");
        element.style.setProperty("--deslocamento-y", "0px");
      });
    });
  }
})();
