document.addEventListener("DOMContentLoaded", () => {
  const lista = document.getElementById("lista-criterios");
  const formInserir = document.getElementById("form-inserir");
  const btnInserir = document.getElementById("btn-inserir");

  // ---------- Validação ----------
  function validar(campo) {
    const grupo = campo.closest(".campo-grupo");
    if (!grupo) return true;
    const erro = grupo.querySelector(".campo-erro");

    const valor = campo.value.trim();
    let msg = "";

    if (valor === "") {
      msg = "Campo obrigatório.";
    } else if (campo.name === "peso" && (Number(valor) < 0 || Number(valor) > 100)) {
      msg = "O peso deve estar entre 0 e 100.";
    } else if (campo.name === "nota_minima" && (Number(valor) < 0 || Number(valor) > 20)) {
      msg = "A nota mínima deve estar entre 0 e 20.";
    }

    erro.textContent = msg;
    erro.hidden = msg === "";
    return msg === "";
  }

  // funciona também nos formulários criados pelo JS
  document.addEventListener("focusout", (e) => validar(e.target));

  document.addEventListener("submit", (e) => {
    let ok = true;
    e.target.querySelectorAll("input").forEach((campo) => {
      if (!validar(campo)) ok = false;
    });
    if (!ok) e.preventDefault();
  });

  // ---------- Criar um campo com o span de erro ----------
  function criarCampo(nome, tipo, valor) {
    const div = document.createElement("div");
    div.className = "campo-grupo";

    const input = document.createElement("input");
    input.name = nome;
    input.type = tipo;
    input.value = valor;
    if (tipo === "number") {
      input.min = "0";
      input.max = "100";
      input.step = "0.01";
    }

    const erro = document.createElement("span");
    erro.className = "campo-erro";
    erro.hidden = true;

    div.append(input, erro);
    return div;
  }

  // ---------- Buscar critérios (AJAX) ----------
  function BuscarCriterios() {
    const xmlhttp = new XMLHttpRequest();
    xmlhttp.open("GET", "/docente/criterios/dados", true);

    xmlhttp.onreadystatechange = function () {
      if (xmlhttp.readyState === 4 && xmlhttp.status === 200) {
        const dados = JSON.parse(xmlhttp.responseText);

        document.getElementById("ano-letivo").textContent = dados["ano_letivo"];
        document.getElementById("nota_minima").value = dados["nota_minima"];

        if (dados["criterios"].length === 0) {
          document.getElementById("sem-criterios").hidden = false;
          return;
        }

        dados["criterios"].forEach((c) => {
          const item = document.createElement("li");
          item.className = "criterio-item";

          // texto + botão alterar
          const texto = document.createElement("span");
          texto.innerHTML = `<strong></strong> <span class="badge estado-submetida"></span>`;
          texto.querySelector("strong").textContent = c["designacao"];
          texto.querySelector(".badge").textContent = "peso " + c["peso"];

          const btnAlterar = document.createElement("button");
          btnAlterar.type = "button";
          btnAlterar.className = "btn btn-contorno btn-pequeno";
          btnAlterar.textContent = "Alterar";

          // formulário de alteração (escondido)
          const form = document.createElement("form");
          form.action = "/docente/criterio";
          form.method = "post";
          form.noValidate = true;
          form.hidden = true;
          form.className = "form-linha";

          const inputId = document.createElement("input");
          inputId.type = "hidden";
          inputId.name = "id_criterio";
          inputId.value = c["id_criterio"];

          const btnGuardar = document.createElement("button");
          btnGuardar.type = "submit";
          btnGuardar.className = "btn btn-primario btn-pequeno";
          btnGuardar.textContent = "Guardar";

          const btnCancelar = document.createElement("button");
          btnCancelar.type = "button";
          btnCancelar.className = "btn btn-contorno btn-pequeno";
          btnCancelar.textContent = "Cancelar";

          form.append(inputId,
                      criarCampo("designacao", "text", c["designacao"]),
                      criarCampo("peso", "number", c["peso"]),
                      btnGuardar, btnCancelar);

          btnAlterar.addEventListener("click", () => {
            texto.hidden = true;
            btnAlterar.hidden = true;
            form.hidden = false;
          });

          btnCancelar.addEventListener("click", () => {
            texto.hidden = false;
            btnAlterar.hidden = false;
            form.hidden = true;
          });

          item.append(texto, btnAlterar, form);
          lista.appendChild(item);
        });
      }
    };

    xmlhttp.send(null);
  }

  // ---------- Inserir critério ----------
  btnInserir.addEventListener("click", () => {
    formInserir.hidden = false;
    btnInserir.hidden = true;
  });

  document.getElementById("btn-cancelar").addEventListener("click", () => {
    formInserir.hidden = true;
    btnInserir.hidden = false;
  });

  BuscarCriterios();
});
