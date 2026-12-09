SET NAMES utf8mb4;

ALTER DATABASE alunos
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS alunos (
    numero INT NOT NULL PRIMARY KEY,
    nif CHAR(9) NOT NULL UNIQUE,
    nome VARCHAR(100) NOT NULL,
    sobrenome VARCHAR(100) NOT NULL,
    telefone VARCHAR(30) NOT NULL,
    email VARCHAR(254) NOT NULL,
    foto_perfil VARCHAR(255) NULL
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

ALTER TABLE alunos
    CONVERT TO CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

INSERT INTO alunos (numero, nif, nome, sobrenome, telefone, email, foto_perfil) VALUES
    (5791, '353512818', 'Sofia', 'Pereira', '+351 928869753', 'sofia.pereira@outlook.com', '5791.jpeg'),
    (9318, '293128650', 'Paula', 'Oliveira', '+351 931055514', 'paula.oliveira@outlook.com', '9318.jpeg'),
    (2622, '226021904', 'João', 'Silva', '+351 911574173', 'joao.silva@outlook.com', '2622.jpeg'),
    (3816, '216983681', 'Maria', 'Santos', '+351 998510676', 'maria.santos@outlook.com', '3816.jpeg'),
    (2621, '354490664', 'Carlos', 'Silva', '+351 974446500', 'carlos.silva@yahoo.com', '2621.jpeg'),
    (5708, '273884883', 'Ricardo', 'Costa', '+351 916365188', 'ricardo.costa@outlook.com', '5708.jpeg'),
    (7851, '139359265', 'Isabel', 'Oliveira', '+351 912494415', 'isabel.oliveira@outlook.com', '7851.jpeg'),
    (1243, '205227678', 'Carlos', 'Pereira', '+351 901588568', 'carlos.pereira@outlook.com', '1243.jpeg')
ON DUPLICATE KEY UPDATE
    nome = VALUES(nome),
    nif = VALUES(nif),
    sobrenome = VALUES(sobrenome),
    telefone = VALUES(telefone),
    email = VALUES(email),
    foto_perfil = VALUES(foto_perfil);
