document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector(".form-candidatura");

  function validar(campo) {
    const erro = campo.parentElement.querySelector(".campo-erro");
    const valor = campo.value.trim();
    let msg = "";

    // data de há 18 anos
    const limite = new Date();
    limite.setFullYear(limite.getFullYear() - 18);

    if (valor === "" && campo.name !== "foto") {
      msg = "Campo obrigatório.";
    } else if (campo.name === "bi" && !/^[0-9]{8}$/.test(valor)) {
      msg = "O BI/CC deve ter 8 dígitos.";
    } else if (campo.name === "bi_comprovativo" && !valor.toLowerCase().endsWith(".pdf")) {
      msg = "O comprovativo deve ser um PDF.";
    } else if (campo.name === "foto" && valor !== "" && !/\.(jpg|jpeg|png|gif|webp)$/i.test(valor)) {
      msg = "A foto deve ser jpg, jpeg, png, gif ou webp.";
    } else if (campo.name === "data_nascimento" && new Date(valor) > limite) {
      msg = "Tem de ter pelo menos 18 anos.";
    } else if (campo.name === "email" && !/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(valor)) {
      msg = "E-mail inválido.";
    } else if (campo.name === "password" && valor.length < 8) {
      msg = "A palavra-passe deve ter pelo menos 8 caracteres.";
    } else if (campo.name === "confirmar" && valor !== form.password.value.trim()) {
      msg = "As palavras-passe não coincidem.";
    }

    erro.textContent = msg;
    erro.hidden = msg === "";
    return msg === "";
  }

  // mostra o erro quando o utilizador sai do campo
  form.querySelectorAll("input").forEach((campo) => {
    campo.addEventListener("blur", () => validar(campo));
  });

  // não submete se houver erros
  form.addEventListener("submit", (e) => {
    let ok = true;
    form.querySelectorAll("input").forEach((campo) => {
      if (!validar(campo)) ok = false;
    });
    if (!ok) e.preventDefault();
  });
});