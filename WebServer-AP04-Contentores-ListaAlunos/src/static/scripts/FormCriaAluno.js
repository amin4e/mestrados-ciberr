function validaNIF(nif, padraoNIF) {
	const expressao = new RegExp(padraoNIF);
	if (!expressao.test(nif)) {
		return false;
	}

	let soma = 0;
	for (let posicao = 0; posicao < 8; posicao++) {
		soma += Number(nif[posicao]) * (9 - posicao);
	}

	const resto = soma % 11;
	let digitoControlo = 11 - resto;
	if (resto < 2) {
		digitoControlo = 0;
	}

	return Number(nif[8]) === digitoControlo;
}

function validaDados(formulario) {
	if (!validaNIF(formulario.nif.value, formulario.dataset.regexNif)) {
		alert("O NIF não é válido ou tem um dígito de controlo incorreto.");
		return false;
	}
	return true;
}
