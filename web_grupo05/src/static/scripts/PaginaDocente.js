document.addEventListener("DOMContentLoaded", () => {
  const tabela = document.getElementById("tabela-candidaturas");
  const tbody = document.getElementById("lista-candidaturas");
  const semCandidaturas = document.getElementById("sem-candidaturas");
  const titulo = document.getElementById("titulo-lista");
  const btnPorAvaliar = document.getElementById("btn-por-avaliar");
  const btnAvaliadas = document.getElementById("btn-avaliadas");

  // cria uma célula <td> com texto
  function celula(texto) {
    const td = document.createElement("td");
    td.textContent = texto;
    return td;
  }

  // estado: "por_avaliar" ou "avaliadas"
  function BuscarCandidaturas(estado) {
    const avaliadas = estado === "avaliadas";

    titulo.textContent = avaliadas ? "Candidaturas avaliadas" : "Candidaturas por avaliar";
    btnAvaliadas.classList.toggle("ativo", avaliadas);
    btnPorAvaliar.classList.toggle("ativo", !avaliadas);
    tbody.innerHTML = "";
    tabela.hidden = true;
    semCandidaturas.hidden = true;

    const xmlhttp = new XMLHttpRequest();
    xmlhttp.open("GET", "/docente/candidaturas?estado=" + estado, true);

    xmlhttp.onreadystatechange = function () {
      if (xmlhttp.readyState === 4 && xmlhttp.status === 200) {
        const dados = JSON.parse(xmlhttp.responseText);

        if (dados.length === 0) {
          semCandidaturas.hidden = false;
          return;
        }

        dados.forEach((c) => {
          const linha = document.createElement("tr");

          // candidato: foto + nome
          const tdNome = document.createElement("td");
          const foto = document.createElement("img");
          foto.className = "avatar";
          foto.src = "/static/images/profile/" + (c["foto"] || "default.svg");
          foto.alt = "";
          tdNome.className = "celula-candidato";
          tdNome.append(foto, c["nome"]);

          // estado
          const tdEstado = document.createElement("td");
          const badge = document.createElement("span");
          badge.className = avaliadas ? "badge estado-avaliada" : "badge estado-por-avaliar";
          badge.textContent = avaliadas ? "Avaliada" : "Por avaliar";
          tdEstado.appendChild(badge);

          // ação
          const tdAcao = document.createElement("td");
          tdAcao.className = "texto-direita";
          const link = document.createElement("a");
          link.href = "/docente/candidatura?id_cand=" + c["id_candidatura"];
          if (avaliadas) {
            link.className = "link";
            link.textContent = "Ver Detalhes";
          } else {
            link.className = "btn btn-primario btn-pequeno";
            link.textContent = "Avaliar";
          }
          tdAcao.appendChild(link);

          linha.append(
            celula(c["id_candidatura"]),
            tdNome,
            celula(c["data_submissao"]),
            celula(avaliadas ? c["pontuacao"] + " / 20" : "—"),
            tdEstado,
            tdAcao
          );
          tbody.appendChild(linha);
        });

        tabela.hidden = false;
      }
    };

    xmlhttp.send(null);
  }

  btnPorAvaliar.addEventListener("click", () => BuscarCandidaturas("por_avaliar"));
  btnAvaliadas.addEventListener("click", () => BuscarCandidaturas("avaliadas"));

  BuscarCandidaturas("por_avaliar");
});
