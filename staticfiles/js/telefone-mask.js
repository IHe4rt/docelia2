document.addEventListener("input", (event) => {
  const input = event.target;
  if (!(input instanceof HTMLInputElement) || !input.matches("[data-telefone-mask]")) return;

  const formatPhone = (value) => {
    const digits = value.replace(/\D/g, "").slice(0, 11);
    if (!digits) return "";

    const areaCode = digits.slice(0, 2);
    const number = digits.slice(2);
    if (digits.length <= 2) return `(${areaCode}`;
    if (digits.length <= 6) return `(${areaCode}) ${number}`;

    const prefixLength = digits.length === 11 ? 5 : 4;
    return `(${areaCode}) ${number.slice(0, prefixLength)}-${number.slice(prefixLength)}`;
  };

  const cursor = input.selectionStart ?? input.value.length;
  const digitsBeforeCursor = input.value.slice(0, cursor).replace(/\D/g, "").length;
  input.value = formatPhone(input.value);

  let position = 0;
  let digitsSeen = 0;
  while (position < input.value.length && digitsSeen < digitsBeforeCursor) {
    if (/\d/.test(input.value[position])) digitsSeen += 1;
    position += 1;
  }
  input.setSelectionRange(position, position);
});
