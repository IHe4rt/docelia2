(() => {
  const dialog = document.querySelector(".confirmacao-pedido");
  if (!dialog || typeof dialog.showModal !== "function") return;

  dialog.close();
  dialog.showModal();
})();
