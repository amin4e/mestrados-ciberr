// Os alunos ficam guardados num objeto, separados pela fonte.
const alunosPorFonte = {};
let fonteAtual = "";
let campoOrdenacao = "";
let ordemAscendente = true;

// Escolhe a forma de fazer o pedido ao servidor.
function carregarAlunos(fonte) {
	fonteAtual = fonte;
	document.getElementById("estado").textContent = "A carregar...";
	document.getElementById("tabelaAlunos").textContent = "";

	const modo = document.querySelector('input[name="modoPedido"]:checked').value;
	if (modo === "ajax") {
		carregarComAjax(fonte);
	} else {
		carregarComFetch(fonte);
	}
}

// Faz o pedido AJAX clássico com XMLHttpRequest.
function carregarComAjax(fonte) {
	const pedido = new XMLHttpRequest();
	pedido.open("GET", "/ListaAlunosRaw?source=" + fonte);

	pedido.onload = function () {
		if (pedido.status === 200) {
			alunosPorFonte[fonte] = JSON.parse(pedido.responseText);
			mostrarTabela();
			document.getElementById("estado").textContent = "";
		} else {
			mostrarErro();
		}
	};

	pedido.onerror = mostrarErro;
	pedido.send();
}

// Faz o mesmo pedido usando a Fetch API.
async function carregarComFetch(fonte) {
	try {
		const resposta = await fetch("/ListaAlunosRaw?source=" + fonte);
		if (!resposta.ok) {
			mostrarErro();
			return;
		}

		alunosPorFonte[fonte] = await resposta.json();
		mostrarTabela();
		document.getElementById("estado").textContent = "";
	} catch (erro) {
		mostrarErro();
		console.log(erro);
	}
}

// Mostra uma mensagem comum se qualquer um dos pedidos falhar.
function mostrarErro() {
	document.getElementById("estado").textContent = "Não foi possível obter os alunos.";
}

// Cria uma célula e coloca nela o texto recebido.
function criarCelula(linha, texto, tipo) {
	const celula = document.createElement(tipo);
	celula.textContent = texto;
	linha.appendChild(celula);
	return celula;
}

// Ordena os dados e desenha a tabela novamente.
function ordenarPor(campo) {
	if (campoOrdenacao === campo) {
		ordemAscendente = !ordemAscendente;
	} else {
		campoOrdenacao = campo;
		ordemAscendente = true;
	}

	mostrarTabela();
}

// Cria a tabela com os alunos guardados no objeto JavaScript.
function mostrarTabela() {
	const alunos = alunosPorFonte[fonteAtual];
	if (!alunos) return;

	if (campoOrdenacao !== "") {
		alunos.sort(function (alunoA, alunoB) {
			let comparacao;
			if (campoOrdenacao === "numero") {
				comparacao = Number(alunoA.numero) - Number(alunoB.numero);
			} else {
				comparacao = alunoA[campoOrdenacao].localeCompare(alunoB[campoOrdenacao]);
			}
			if (ordemAscendente) return comparacao;
			return -comparacao;
		});
	}

	const tabela = document.createElement("table");
	const cabecalho = document.createElement("thead");
	const linhaCabecalho = document.createElement("tr");
	criarCelula(linhaCabecalho, "Índice", "th");

	const colunas = ["numero", "nome", "sobrenome"];
	const titulos = ["Número", "Nome", "Sobrenome"];
	for (let i = 0; i < colunas.length; i++) {
		const celula = criarCelula(linhaCabecalho, "", "th");
		const botao = document.createElement("button");
		botao.type = "button";
		botao.textContent = titulos[i];
		botao.onclick = function () { ordenarPor(colunas[i]); };
		celula.appendChild(botao);
	}
	cabecalho.appendChild(linhaCabecalho);
	tabela.appendChild(cabecalho);

	const corpo = document.createElement("tbody");
	for (let i = 0; i < alunos.length; i++) {
		const aluno = alunos[i];
		const linha = document.createElement("tr");
		criarCelula(linha, i + 1, "td");

		const celulaNumero = document.createElement("td");
		const ligacao = document.createElement("a");
		ligacao.href = "/MostraAluno?numero=" + aluno.numero + "&source=" + encodeURIComponent(fonteAtual) + "&mode=interativa";
		ligacao.textContent = aluno.numero;
		celulaNumero.appendChild(ligacao);
		linha.appendChild(celulaNumero);
		criarCelula(linha, aluno.nome, "td");
		criarCelula(linha, aluno.sobrenome, "td");
		corpo.appendChild(linha);
	}

	tabela.appendChild(corpo);
	document.getElementById("tabelaAlunos").replaceChildren(tabela);
}

// Prepara os botões das fontes de dados quando o HTML chama esta função.
function iniciarPagina() {
	const botoes = document.querySelectorAll("#fontesDados button");
	const fonte = new URLSearchParams(window.location.search).get("source");
	for (let i = 0; i < botoes.length; i++) {
		botoes[i].onclick = function () {
			carregarAlunos(botoes[i].dataset.source);
		};
		if (botoes[i].dataset.source === fonte) {
			carregarAlunos(fonte);
		}
	}
}
