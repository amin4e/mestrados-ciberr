document.addEventListener("DOMContentLoaded", () => {

  // cria o span de erro (usado nos critérios)
  function criarErro() {
    const span = document.createElement("span");
    span.className = "campo-erro";
    span.hidden = true;
    return span;
  }

  function BuscarDados() {
    const xmlhttp = new XMLHttpRequest();
    xmlhttp.open("GET", "/buscardadoscandidatura", true);

    xmlhttp.onreadystatechange = function () {
      if (xmlhttp.readyState === 4 && xmlhttp.status === 200) {
        const dados = JSON.parse(xmlhttp.responseText);
        const edicao = document.getElementById("edicao");
        const container = document.getElementById("divcriterios");

        if (edicao && dados.length > 0) {
          edicao.value = dados[0]["ano_letivo"];
        }

        dados.forEach((criterio) => {
          const id = criterio["id_criterio"];
          const nome = criterio["designacao"];

          const bloco = document.createElement("div");
          bloco.className = "criterio-bloco";

          // 1) Nome do critério
          const divNome = document.createElement("div");
          const labelNome = document.createElement("label");
          labelNome.htmlFor = `criterio_${id}`;
          labelNome.textContent = nome;
          const inputId = document.createElement("input");
          inputId.type = "hidden";
          inputId.id = `criterio_${id}`;
          inputId.name = "criterio_id";
          inputId.value = id;
          labelNome.className = "criterio-nome";
          divNome.append(labelNome, inputId);

          // 2) Nota do critério
          const divNota = document.createElement("div");
          divNota.className = "campo-grupo";
          const labelNota = document.createElement("label");
          labelNota.htmlFor = `nota_criterio_${id}`;
          labelNota.textContent = "Nota (0 a 20)";
          const inputNota = document.createElement("input");
          inputNota.id = `nota_criterio_${id}`;
          inputNota.name = `nota_criterio_${id}`;
          inputNota.type = "number";
          inputNota.min = "0";
          inputNota.max = "20";
          inputNota.step = "0.01";
          divNota.append(labelNota, inputNota, criarErro());

          // 3) Comprovativo (PDF)
          const divPdf = document.createElement("div");
          divPdf.className = "campo-grupo";
          const labelPdf = document.createElement("label");
          labelPdf.htmlFor = `comprovativo_${id}`;
          labelPdf.textContent = "Comprovativo (PDF)";
          const inputPdf = document.createElement("input");
          inputPdf.id = `comprovativo_${id}`;
          inputPdf.name = `comprovativo_${id}`;
          inputPdf.type = "file";
          inputPdf.accept = ".pdf";
          divPdf.append(labelPdf, inputPdf, criarErro());

          bloco.append(divNome, divNota, divPdf);
          container.appendChild(bloco);
        });
      }
    };

    xmlhttp.send(null);
  }

  BuscarDados();

  // ---------- Habilitações ----------
  const lista = document.getElementById("lista-habilitacoes");
  const btnAdd = document.getElementById("btn-add-habilitacao");
  const modelo = document.getElementById("modelo-habilitacao");

  let contador = 0;

  function numerar() {
    lista.querySelectorAll(".habilitacao-titulo").forEach((titulo, i) => {
      titulo.textContent = (i + 1) + "ª Habilitação";
    });
  }

  btnAdd.addEventListener("click", () => {
    contador++;

    const bloco = modelo.cloneNode(true);
    bloco.removeAttribute("id");
    bloco.hidden = false;

    bloco.querySelectorAll("[id]").forEach(el => el.id = el.id + "_" + contador);
    bloco.querySelectorAll("label[for]").forEach(l => l.htmlFor = l.htmlFor + "_" + contador);
    bloco.querySelectorAll("[name]").forEach(el => el.name = el.name + "_" + contador);

    bloco.querySelector(".btn-remover").addEventListener("click", () => {
      bloco.remove();
      numerar();
    });

    lista.appendChild(bloco);
    numerar();
    resumo.hidden = true; // esconde o aviso ao adicionar
  });

  // ---------- Validações ----------
  const form = document.querySelector(".form-candidatura");
  const resumo = document.getElementById("erro-resumo");

  function validar(campo) {
    // só valida campos dentro de um .campo-grupo (ignora botões, hidden e readonly)
    const grupo = campo.closest(".campo-grupo");
    if (!grupo || campo.type === "hidden" || campo.readOnly) return true;
    const erro = grupo.querySelector(".campo-erro");

    let msg = "";
    const vazio = campo.type === "file" ? campo.files.length === 0 : campo.value.trim() === "";

    if (vazio) {
      msg = "Campo obrigatório.";
    } else if (campo.type === "number" && campo.max !== "" && (campo.value < 0 || campo.value > 20)) {
      msg = "A nota deve estar entre 0 e 20.";
    }

    erro.textContent = msg;
    erro.hidden = msg === "";
    return msg === "";
  }

  form.addEventListener("focusout", (e) => validar(e.target));
  form.addEventListener("change", (e) => validar(e.target));

  form.addEventListener("submit", (e) => {
    let ok = true;

    if (lista.children.length === 0) {
      resumo.textContent = "Adicione pelo menos uma habilitação.";
      resumo.hidden = false;
      ok = false;
    }

    form.querySelectorAll("input, select").forEach((campo) => {
      if (campo.closest("#modelo-habilitacao")) return; // ignora o modelo escondido
      if (!validar(campo)) ok = false;
    });

    if (!ok) e.preventDefault();
  });

});