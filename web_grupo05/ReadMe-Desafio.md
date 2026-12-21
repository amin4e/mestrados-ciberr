# Desafio de Implementação — Autenticação de Utilizadores

## Objetivo

Evoluir a aplicação `WebServer-AP04-Contentores-ListaAlunos`, acrescentando registo de contas, confirmação por e-mail e acesso autenticado aos dados dos alunos/utilizadores.

Pretende-se uma aplicação funcional e coerente. A organização do código, o desenho da interface e as opções de implementação são da responsabilidade de cada grupo e devem resultar da sua investigação.

## Funcionalidades obrigatórias

- **Registo com validação por e-mail:** após o registo, o utilizador deve receber uma mensagem com um *link* para confirmar a conta. A conta só pode ser utilizada depois dessa confirmação.
- **Login e logout:** permitir iniciar sessão com e-mail e palavra-chave e terminar a sessão. A autenticação deve manter-se durante a navegação.
- **Acesso protegido:** apenas utilizadores autenticados podem consultar a lista dinâmica e os dados individuais dos alunos, incluindo acessos diretos aos dados dos alunos.
- **Lista dinâmica:** retirar a lista estática e permitir abrir os dados de cada aluno a partir da lista dinâmica.
- **Validação e erros:** validar os dados introduzidos e apresentar mensagens claras quando uma operação não puder ser concluída. No registo, pedir a confirmação da palavra-chave. As palavra-chave não podem ser guardadas em texto simples.
- **Validação de dados:** as regras de validação dos dados devem ser coerentes entre o *browser* e o servidor. Devem ser utilizados *templates* `Flask/Jinja` e expressões regulares.
- **Apresentação:** aplicar um estilo comum às páginas, com formulários e dados legíveis e uma apresentação adequada das fotografias dos alunos.

Cada grupo deve escolher uma única base de dados entre `MySQL`, `PostgreSQL` ou `Oracle` e desenvolver a solução para essa opção. A versão com ficheiros pode ser usada como apoio à compreensão e ao desenvolvimento, mas não substitui a utilização da base de dados escolhida.

## Valorizações

Serão valorizadas as opções que contemplem as seguintes opções/sugestões. Cada grupo é livre de escolher outras melhorias/sugestões que achar mais conveniente.

- Centralizar a proteção das rotas, investigando, por exemplo, o conceito de decorador.
- Após o *login*, regressar ao recurso protegido que o utilizador tinha tentado consultar.
- Tornar os *links* de confirmação utilizáveis uma única vez e limitar a sua validade, por exemplo, a cinco minutos.
- Remover automaticamente contas que não tenham sido confirmadas dentro do prazo.
- Evitar que uma operação incompleta deixe dados parcialmente criados, nomeadamente quando o envio do e-mail falha.
- Tirar partido das transações `SQL`.
- Dar *feedback* visual sobre a validade dos campos enquanto o utilizador preenche os formulários. Como sugestão tirar partido das opções `valid` e  `invalid` do `CSS`.
- Melhorar a consulta da lista, a apresentação dos cartões e a utilização em diferentes dimensões de ecrã.

## Liberdade de implementação

Não é exigida uma estrutura de ficheiros, biblioteca, paleta de cores ou sequência de páginas específica. Cada grupo pode reorganizar e melhorar a aplicação, desde que preservem as funcionalidades obrigatórias.

A utilização de ferramentas de Inteligência Artificial não é proibida. No entanto, cada grupo 
terá de conseguir explicar as escolhas efetuadas e demonstrar o funcionamento da solução, incluindo situações de erro.

As credenciais necessárias à configuração não devem ficar incorporadas no código da aplicação.

