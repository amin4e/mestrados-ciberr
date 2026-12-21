document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("form");
  const email = document.getElementById("email");
  const pass = document.getElementById("password");

  function validar(campo) {
    const erro = campo.parentElement.querySelector(".campo-erro");
    const valor = campo.value.trim();
    let msg = "";

    if (valor === "") {
      msg = "Campo obrigatório.";
    } else if (campo === email && !/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(valor)) {
      msg = "E-mail inválido.";
    }

    erro.textContent = msg;
    erro.hidden = msg === "";
    return msg === "";
  }

  email.addEventListener("blur", () => validar(email));
  pass.addEventListener("blur", () => validar(pass));

  form.addEventListener("submit", (e) => {
    const emailOk = validar(email);
    const passOk = validar(pass);
    if (!emailOk || !passOk) e.preventDefault();
  });
});