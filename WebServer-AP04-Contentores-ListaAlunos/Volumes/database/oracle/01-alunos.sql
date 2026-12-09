ALTER SESSION SET CONTAINER = FREEPDB1;

CREATE TABLE alunos_app.alunos (
    numero NUMBER(4) PRIMARY KEY,
    nif CHAR(9) NOT NULL UNIQUE,
    nome VARCHAR2(100 CHAR) NOT NULL,
    sobrenome VARCHAR2(100 CHAR) NOT NULL,
    telefone VARCHAR2(30 CHAR) NOT NULL,
    palavrapasse VARCHAR2(20 CHAR) NOT NULL,
    email VARCHAR2(254 CHAR) NOT NULL,
    foto_perfil VARCHAR2(255 CHAR),
    confirmado char (1),
    cod VARCHAR2(6)
);

/*CREATE TABLE CANDIDATO (
    ID_CANDIDATO NUMBER AUTO_INCREMENT PRIMARY KEY,
    BI VARCHAR2(20) UNIQUE NOT NULL,
    NOME VARCHAR2(100) NOT NULL,
    PALAVRAPASSE VARCHAR2(20) NOT NULL,
    CONFIRMADO CHAR (1) NOT NULL,
    DATA_NASCIMENTO DATE NOT NULL,
    TELEFONE VARCHAR2(20),
    EMAIL VARCHAR2(100) UNIQUE NOT NULL,
    FOTO VARCHAR2(100)
);*/
INSERT ALL
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (5791, '353512818', 'Sofia', 'Pereira', '+351 928869753', 'Sof#9142', 'sofiapereira@outlook.com', '5791.jpeg', '1', '482910')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (9318, '293128650', 'Paula', 'Oliveira', '+351 931055514', 'Pau!7319', 'paula.oliveira@outlook.com', '9318.jpeg', '1', '193847')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (2622, '226021904', 'João', 'Silva', '+351 911574173', 'Joa@5082', 'joao.silva@outlook.com', '2622.jpeg', '0', '762014')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (3816, '216983681', 'Maria', 'Santos', '+351 998510676', 'Mar#6421', 'maria.santos@outlook.com', '3816.jpeg', '1', '550192')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (2621, '354490664', 'Carlos', 'Silva', '+351 974446500', 'Car$8830', 'carlos.silva@yahoo.com', '2621.jpeg', '1', '839201')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (5708, '273884883', 'Ricardo', 'Costa', '+351 916365188', 'Ric!2195', 'ricardo.costa@outlook.com', '5708.jpeg', '0', '604718')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (7851, '139359265', 'Isabel', 'Oliveira', '+351 912494415', 'Isa@3904', 'isabel.oliveira@outlook.com', '7851.jpeg', '1', '918273')
    INTO alunos_app.alunos (numero, nif, nome, sobrenome, telefone, palavrapasse, email, foto_perfil, confirmado, cod)
        VALUES (1243, '205227678', 'Carlos', 'Pereira', '+351 901588568', 'Car#4756', 'carlos.pereira@outlook.com', '1243.jpeg', '0', '329485')

SELECT 1 FROM dual;
