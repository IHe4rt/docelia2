(() => {
  const carousel = document.querySelector("[data-carousel]");
  if (!carousel) return;

  const track = carousel.querySelector("[data-carousel-track]");
  const slides = [...carousel.querySelectorAll(".promocao")];
  const dotsContainer = carousel.querySelector("[data-carousel-dots]");
  const previous = carousel.querySelector("[data-carousel-prev]");
  const next = carousel.querySelector("[data-carousel-next]");
  let current = 0;
  let startX = null;

  const dots = slides.map((_, index) => {
    const dot = document.createElement("button");
    dot.type = "button";
    dot.className = "promocoes__indicador";
    dot.setAttribute("aria-label", `Ir para promoção ${index + 1}`);
    dot.addEventListener("click", () => show(index));
    dotsContainer.appendChild(dot);
    return dot;
  });

  function show(index) {
    current = (index + slides.length) % slides.length;
    track.style.transform = `translateX(-${current * 100}%)`;
    dots.forEach((dot, dotIndex) => {
      dot.setAttribute("aria-current", dotIndex === current ? "true" : "false");
    });
  }

  previous.addEventListener("click", () => show(current - 1));
  next.addEventListener("click", () => show(current + 1));

  carousel.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") show(current - 1);
    if (event.key === "ArrowRight") show(current + 1);
  });

  carousel.addEventListener("touchstart", (event) => {
    startX = event.touches[0].clientX;
  }, { passive: true });

  carousel.addEventListener("touchend", (event) => {
    if (startX === null) return;
    const difference = event.changedTouches[0].clientX - startX;
    if (Math.abs(difference) > 45) show(current + (difference < 0 ? 1 : -1));
    startX = null;
  }, { passive: true });

  show(0);

  const combo = carousel.querySelector("[data-combo-sabores]");
  if (!combo) return;

  const comboLink = combo.parentElement.querySelector("[data-combo-link]");
  const counter = document.querySelector("#combo-contador");
  const preview = carousel.querySelector("[data-combo-preview]");
  const slots = [...carousel.querySelectorAll("[data-combo-slots] li")];
  if (!comboLink || !counter || !preview || slots.length !== 4) return;

  const colors = {
    Chocolate: "#7A342C",
    Limão: "#D9C85C",
    Morango: "#D87483",
    "Leite Ninho": "#E8C9A6",
    Coco: "#F1E5CF",
    "Doce de leite": "#BD8050",
  };
  const surpresaColors = ["#9F6A9E", "#E6AE63", "#6FA18A", "#CF7882"];

  function updateCombo() {
    const selected = [...combo.querySelectorAll('[aria-pressed="true"]')]
      .map((button) => button.dataset.sabor);
    const fatiasSurpresa = 4 - selected.length;
    const saboresPreview = [
      ...selected,
      ...Array.from({ length: fatiasSurpresa }, (_, index) => `Surpresa ${index + 1}`),
    ];

    counter.textContent = fatiasSurpresa
      ? `${selected.length} sabores escolhidos + ${fatiasSurpresa} fatias surpresa`
      : "4 sabores escolhidos";
    preview.setAttribute(
      "aria-label",
      `Combo com ${saboresPreview.join(", ")}`,
    );
    slots.forEach((slot, index) => {
      const sabor = saboresPreview[index];
      slot.textContent = sabor;
      const cor = colors[sabor] || surpresaColors[index - selected.length];
      preview.style.setProperty(`--fatia-${index + 1}`, cor);
    });

    const url = new URL(comboLink.href, window.location.origin);
    url.searchParams.set("quantidade", "4");
    url.searchParams.set(
      "sabor",
      `${selected.join(", ")}${fatiasSurpresa ? ` + ${fatiasSurpresa} fatias surpresa` : ""}`,
    );
    comboLink.href = `${url.pathname}${url.search}`;
  }

  combo.querySelectorAll("[data-sabor]").forEach((button) => {
    button.addEventListener("click", () => {
      const active = button.getAttribute("aria-pressed") === "true";
      const selectedCount = combo.querySelectorAll('[aria-pressed="true"]').length;

      if (active && selectedCount <= 2) {
        counter.textContent = "Escolha pelo menos 2 sabores para montar o combo.";
        return;
      }

      if (!active && selectedCount >= 4) {
        counter.textContent = "Máximo de 4 fatias selecionadas";
        return;
      }

      button.setAttribute("aria-pressed", active ? "false" : "true");
      updateCombo();
    });
  });

  updateCombo();
})();
