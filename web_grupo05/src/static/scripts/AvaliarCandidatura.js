document.addEventListener("DOMContentLoaded", () => {
  const graus = { 1: "Licenciatura", 2: "Pós-Graduação", 3: "Mestrado" };

  // cria uma célula <td> com texto
  function celula(texto) {
    const td = document.createElement("td");
    td.textContent = texto;
    return td;
  }

  // cria uma célula <td> com o link para o PDF
  function celulaPdf(caminho) {
    const td = document.createElement("td");
    if (caminho) {
      const link = document.createElement("a");
      link.href = "/docente/comprovativo/" + caminho;
      link.target = "_blank";
      link.className = "link-pdf";
      link.textContent = caminho.split("/").pop();
      td.appendChild(link);
    }
    return td;
  }

  // ---------- Buscar dados da candidatura (AJAX) ----------
  function BuscarCandidatura() {
    const xmlhttp = new XMLHttpRequest();
    xmlhttp.open("GET", "/docente/candidatura/dados?id_cand=" + ID_CANDIDATURA, true);

    xmlhttp.onreadystatechange = function () {
      if (xmlhttp.readyState === 4 && xmlhttp.status === 200) {
        const dados = JSON.parse(xmlhttp.responseText);
        const cand = dados["candidatura"];

        // dados do candidato
        document.getElementById("nome").textContent = cand["nome"];
        document.getElementById("email").textContent = cand["email"];
        const estado = document.getElementById("estado");
        estado.textContent = cand["estado"];
        estado.className = "badge estado-" + cand["estado"].toLowerCase().replaceAll(" ", "-");

        if (cand["bi_comprovativo"]) {
          const linkBi = document.getElementById("link-bi");
          linkBi.href = "/docente/comprovativo/" + cand["bi_comprovativo"];
          linkBi.hidden = false;
        }

        // habilitações
        const tbodyHab = document.getElementById("lista-habilitacoes");
        dados["habilitacoes"].forEach((h) => {
          const linha = document.createElement("tr");
          linha.append(celula(graus[h["grau"]]), celula(h["instituicao"]), celula(h["curso"]),
                       celula(h["ano_conclusao"]), celula(h["nota_final"]), celulaPdf(h["comprovativo"]));
          tbodyHab.appendChild(linha);
        });

        // critérios
        const tbodyCrit = document.getElementById("lista-criterios");
        dados["criterios"].forEach((c) => {
          const linha = document.createElement("tr");
          linha.append(celula(c["designacao"]), celula(c["peso"]), celula(c["nota"]), celulaPdf(c["comprovativo"]));
          tbodyCrit.appendChild(linha);
        });

        // se o docente já avaliou, preenche o formulário
        if (dados["avaliacao"]) {
          document.getElementById("pontuacao").value = dados["avaliacao"]["pontuacao"];
          document.getElementById("comentario").value = dados["avaliacao"]["comentario"] || "";
        }
      }
    };

    xmlhttp.send(null);
  }

  // ---------- Validação ----------
  const form = document.getElementById("form-avaliacao");

  function validar(campo) {
    const grupo = campo.closest(".campo-grupo");
    if (!grupo) return true;
    const erro = grupo.querySelector(".campo-erro");

    const valor = campo.value.trim();
    let msg = "";

    if (campo.name === "pontuacao") {
      if (valor === "") {
        msg = "Campo obrigatório.";
      } else if (Number(valor) < 0 || Number(valor) > 20) {
        msg = "A pontuação deve estar entre 0 e 20.";
      }
    } else if (campo.name === "comentario" && valor.length > 500) {
      msg = "Máximo de 500 caracteres.";
    }

    erro.textContent = msg;
    erro.hidden = msg === "";
    return msg === "";
  }

  form.addEventListener("focusout", (e) => validar(e.target));

  form.addEventListener("submit", (e) => {
    const ok1 = validar(document.getElementById("pontuacao"));
    const ok2 = validar(document.getElementById("comentario"));
    if (!ok1 || !ok2) e.preventDefault();
  });

  BuscarCandidatura();
});
