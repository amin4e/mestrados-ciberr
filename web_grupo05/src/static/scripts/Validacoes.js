// Validação simples para os formulários das páginas do candidato e do docente.
// Cada campo deve estar num <div class="campo-grupo"> com um <span class="campo-erro" hidden></span>.
document.addEventListener("DOMContentLoaded", () => {

  function validar(campo) {
    // só valida campos que estão dentro de um .campo-grupo (ignora botões e hidden)
    const grupo = campo.closest(".campo-grupo");
    if (!grupo) return true;
    const erro = grupo.querySelector(".campo-erro");

    const valor = campo.value.trim();
    let msg = "";

    if (campo.required && valor === "") {
      msg = "Campo obrigatório.";
    } else if (campo.type === "number" && valor !== "" &&
               (Number(valor) < Number(campo.min) || Number(valor) > Number(campo.max))) {
      msg = `O valor deve estar entre ${campo.min} e ${campo.max}.`;
    } else if (campo.maxLength > 0 && valor.length > campo.maxLength) {
      msg = `Máximo de ${campo.maxLength} caracteres.`;
    }

    erro.textContent = msg;
    erro.hidden = msg === "";
    return msg === "";
  }

  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("focusout", (e) => validar(e.target));

    form.addEventListener("submit", (e) => {
      let ok = true;
      form.querySelectorAll("input, textarea, select").forEach((campo) => {
        if (!validar(campo)) ok = false;
      });
      if (!ok) e.preventDefault();
    });
  });
});
