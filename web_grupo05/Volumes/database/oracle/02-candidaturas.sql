ALTER SESSION SET CONTAINER = FREEPDB1;

CREATE TABLE alunos_app.EDICAO (
    id_edicao INT PRIMARY KEY,
    ano_letivo VARCHAR(20) NOT NULL,
    vagas INT NOT NULL,
    nota_minima DECIMAL(4,2) DEFAULT 10 NOT NULL,
    data_inicio_candidatura TIMESTAMP NOT NULL,
    data_fim_candidatura TIMESTAMP NOT NULL,
    data_inicio_reclamacao TIMESTAMP NOT NULL,
    data_fim_reclamacao TIMESTAMP NOT NULL,
    CHECK (
        vagas > 0
        AND data_fim_candidatura > data_inicio_candidatura
        AND data_fim_reclamacao > data_inicio_reclamacao
    )
);


CREATE TABLE alunos_app.Tipo (
    id_tipo INT PRIMARY KEY,
    tipo VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE alunos_app.CRITERIO (
    id_criterio INT PRIMARY KEY,
    designacao VARCHAR(100) NOT NULL UNIQUE,
    peso DECIMAL(5,2) NOT NULL,
    id_edicao INT NOT NULL,
    FOREIGN KEY (id_edicao) REFERENCES alunos_app.EDICAO(id_edicao) ON DELETE CASCADE,
    CHECK (peso between 0 and 100)
);

CREATE TABLE alunos_app.LISTA (
    id_lista INT PRIMARY KEY,
    tipo INT NOT NULL,
    data_publicacao TIMESTAMP NOT NULL,
    id_edicao INT NOT NULL,
    FOREIGN KEY (id_edicao) REFERENCES alunos_app.EDICAO(id_edicao) ON DELETE CASCADE
);

CREATE TABLE alunos_app.COMISSAO (
    id_comissao INT PRIMARY KEY,
    designacao VARCHAR(100) NOT NULL,
    id_edicao INT NOT NULL, 
    FOREIGN KEY (id_edicao) REFERENCES alunos_app.EDICAO(id_edicao) ON DELETE CASCADE
);

CREATE TABLE alunos_app.UTILIZADOR (
    id_utilizador INT PRIMARY KEY,
    bi int NOT NULL UNIQUE,
    nome VARCHAR(100) NOT NULL,
    data_nascimento DATE NOT NULL,
    email VARCHAR(50) NOT NULL UNIQUE,
    password varchar(200) NOT NULL,
    id_comissao INT,
    FOREIGN KEY (id_comissao) REFERENCES alunos_app.COMISSAO(id_comissao),
    email_verificado INT DEFAULT 0,
    token VARCHAR(6),
    token_expira TIMESTAMP,
    bi_comprovativo VARCHAR(100) NOT NULL,
    foto VARCHAR (100)
);

CREATE TABLE alunos_app.UTILIZADOR_TIPO (
    id_tipo INT NOT NULL,
    id_utilizador INT NOT NULL,
    PRIMARY KEY (id_tipo, id_utilizador),
    FOREIGN KEY (id_tipo) REFERENCES alunos_app.Tipo(id_tipo) ON DELETE CASCADE,
    FOREIGN KEY (id_utilizador) REFERENCES alunos_app.UTILIZADOR(id_utilizador) ON DELETE CASCADE
);

CREATE TABLE alunos_app.CANDIDATURA (
    id_candidatura INT PRIMARY KEY,
    estado VARCHAR(30) NOT NULL,
    data_submissao TIMESTAMP NOT NULL,
    id_utilizador INT NOT NULL,
    id_edicao INT NOT NULL,
    FOREIGN KEY (id_utilizador) REFERENCES alunos_app.UTILIZADOR(id_utilizador) ON DELETE CASCADE,
    FOREIGN KEY (id_edicao) REFERENCES alunos_app.EDICAO(id_edicao) ON DELETE CASCADE
);
CREATE TABLE alunos_app.HABILITACAO (
    id_habilitacao INT PRIMARY KEY,
    grau INT NOT NULL,
    instituicao VARCHAR(100) NOT NULL,
    curso VARCHAR(100) NOT NULL,
    ano_conclusao INT NOT NULL,
    comprovativo VARCHAR(100),
    nota_final DECIMAL(4,2) NOT NULL,
    id_candidatura INT NOT NULL,
    FOREIGN KEY (id_candidatura) REFERENCES alunos_app.CANDIDATURA(id_candidatura) ON DELETE CASCADE,
    CHECK (nota_final between 0 and 20)
);

CREATE TABLE alunos_app.POSICAO (
    id_posicao INT PRIMARY KEY,
    numero INT NOT NULL,
    pontuacao_final DECIMAL(5,2) NOT NULL,
    id_candidatura INT NOT NULL,
    id_lista INT NOT NULL,
    FOREIGN KEY (id_candidatura) REFERENCES alunos_app.CANDIDATURA(id_candidatura) ON DELETE CASCADE,
    FOREIGN KEY (id_lista) REFERENCES alunos_app.LISTA(id_lista) ON DELETE CASCADE,
    CHECK (numero > 0 AND pontuacao_final between 0 and 20)
);

CREATE TABLE alunos_app.UTILIZADOR_CANDIDATURA (
    id_utilizador INT ,
    id_candidatura INT,
    PRIMARY KEY (id_utilizador, id_candidatura),
    FOREIGN KEY (id_utilizador) REFERENCES alunos_app.UTILIZADOR(id_utilizador) ON DELETE CASCADE,
    FOREIGN KEY (id_candidatura) REFERENCES alunos_app.CANDIDATURA(id_candidatura) ON DELETE CASCADE
);

CREATE TABLE alunos_app.AVALIACAO (
    id_avaliacao INT PRIMARY KEY,
    pontuacao DECIMAL (4,2) NOT NULL,
    comentario VARCHAR (500),
    id_utilizador INT ,
    id_candidatura INT,
    FOREIGN KEY (id_utilizador) REFERENCES alunos_app.UTILIZADOR(id_utilizador) ON DELETE CASCADE,
    FOREIGN KEY (id_candidatura) REFERENCES alunos_app.CANDIDATURA(id_candidatura) ON DELETE CASCADE,
    CHECK (pontuacao between 0 and 20)
);

CREATE TABLE alunos_app.RECLAMACAO (
    id_reclamacao INT PRIMARY KEY,
    data_submissao DATE NOT NULL,
    estado VARCHAR(15) NOT NULL,
    comentario VARCHAR(500) NOT NULL,
    resposta VARCHAR(500),
    id_candidatura INT,
    FOREIGN KEY (id_candidatura) REFERENCES alunos_app.CANDIDATURA(id_candidatura) ON DELETE CASCADE
);

CREATE TABLE alunos_app.DOCUMENTO (
    id_documento INT PRIMARY KEY,
    id_reclamacao INT,
    documento VARCHAR(100) NOT NULL,
    FOREIGN KEY (id_reclamacao) REFERENCES alunos_app.RECLAMACAO(id_reclamacao) ON DELETE CASCADE
);

CREATE TABLE alunos_app.CRITERIO_CANDIDATURA(
id_criterio INT NOT NULL,
id_candidatura INT NOT NULL,
peso_criterio DECIMAL (4,2) NOT NULL,
comprovativo varchar(100),
PRIMARY KEY(id_criterio, id_candidatura),
FOREIGN KEY (id_criterio) REFERENCES alunos_app.CRITERIO(id_criterio) ON DELETE CASCADE,
FOREIGN KEY (id_candidatura) REFERENCES alunos_app.CANDIDATURA (id_candidatura) ON DELETE CASCADE
);

-- =====================================================================
--  Dados para testar
-- =====================================================================

INSERT INTO alunos_app.TIPO (id_tipo, tipo) VALUES (1, 'Candidato');
INSERT INTO alunos_app.TIPO (id_tipo, tipo) VALUES (2, 'Docente');
INSERT INTO alunos_app.TIPO (id_tipo, tipo) VALUES (3, 'Admin');

-- edição 2026/2027: candidaturas e reclamações abertas em dezembro de 2026 (para testar)
INSERT INTO alunos_app.EDICAO (id_edicao, ano_letivo, vagas, nota_minima,
    data_inicio_candidatura, data_fim_candidatura, data_inicio_reclamacao, data_fim_reclamacao)
VALUES (1, '2026/2027', 2, 10,
    TIMESTAMP '2026-09-01 00:00:00', TIMESTAMP '2027-01-31 23:59:59',
    TIMESTAMP '2026-12-01 00:00:00', TIMESTAMP '2027-02-15 23:59:59');

INSERT INTO alunos_app.COMISSAO (id_comissao, designacao, id_edicao)
VALUES (1, 'Comissão do Mestrado 2026/2027', 1);

INSERT INTO alunos_app.CRITERIO (id_criterio, designacao, peso, id_edicao) VALUES (1, 'Experiência profissional', 40, 1);
INSERT INTO alunos_app.CRITERIO (id_criterio, designacao, peso, id_edicao) VALUES (2, 'Certificações', 30, 1);
INSERT INTO alunos_app.CRITERIO (id_criterio, designacao, peso, id_edicao) VALUES (3, 'Carta de motivação', 30, 1);

-- docente e admin: docente@enidh.pt / docente123
INSERT INTO alunos_app.UTILIZADOR (id_utilizador, bi, nome, data_nascimento, email, password, id_comissao, email_verificado, bi_comprovativo)
VALUES (1, 11111111, 'Ana Docente', DATE '1980-05-10', 'docente@enidh.pt',
    'scrypt:32768:8:1$qsJmUdcEvOzL42Ts$b9765489cb059b350ca8200ebac3d0c6bc1890b62920f4f124e714f8f2db657176af8e5f76efccc5bc34a485fff8bafd7bafde294c02279a5e93b08b0cc09955',
    1, 1, 'comprovativos/bi_11111111.pdf');
INSERT INTO alunos_app.UTILIZADOR_TIPO (id_tipo, id_utilizador) VALUES (2, 1);
INSERT INTO alunos_app.UTILIZADOR_TIPO (id_tipo, id_utilizador) VALUES (3, 1);

-- candidato já confirmado: candidato@enidh.pt / candidato123
INSERT INTO alunos_app.UTILIZADOR (id_utilizador, bi, nome, data_nascimento, email, password, email_verificado, bi_comprovativo)
VALUES (2, 22222222, 'Rui Candidato', DATE '2000-03-15', 'candidato@enidh.pt',
    'scrypt:32768:8:1$HCV2JPjL3j61eF7X$c6f35732fff2a759cdac78b5f9846506728e2feabe2404f6ea24cbfa76b82108ec7e35aa71f553dd81ac98c912078cfa86cd91bf13fbba422387a5ca325cc324',
    1, 'comprovativos/bi_22222222.pdf');
INSERT INTO alunos_app.UTILIZADOR_TIPO (id_tipo, id_utilizador) VALUES (1, 2);

COMMIT;
