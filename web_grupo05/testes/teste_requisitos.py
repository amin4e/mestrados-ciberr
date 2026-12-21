# =====================================================================
#  TESTES DOS REQUISITOS
#
#  Correr a partir da pasta do projeto:
#      python testes/teste_requisitos.py
#
#  Usa uma base de dados SQLite temporária criada a partir do script
#  Volumes/database/oracle/02-candidaturas.sql (não precisa do Docker
#  nem do Oracle) e uma cópia da pasta src (não suja o projeto).
#  O envio de e-mails é simulado.
# =====================================================================
import io
import os
import re
import shutil
import sqlite3
import sys
import tempfile

PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_oracle

# ---------- preparar cópia da app e base de dados ----------
PASTA = tempfile.mkdtemp(prefix="teste_candidaturas_")
shutil.copytree(os.path.join(PROJETO, "src"), os.path.join(PASTA, "src"),
                ignore=shutil.ignore_patterns("private", "__pycache__"))
fake_oracle.DB = os.path.join(PASTA, "teste.db")
fake_oracle.criar_bd(os.path.join(PROJETO, "Volumes", "database", "oracle", "02-candidaturas.sql"))

sys.path.insert(0, PASTA)
os.chdir(os.path.join(PASTA, "src"))
os.environ.setdefault("SECRET_KEY", "teste")

import logging
logging.disable(logging.CRITICAL)          # esconde os logs da app durante os testes

from src import Server
app = Server.app
app.config["TESTING"] = True

emails = []
Server.mail.send = lambda msg: emails.append(msg)


# ---------- ajudas ----------
resultados = {}      # requisito -> [(ok, descrição)]


def verifica(requisito, condicao, descricao):
    resultados.setdefault(requisito, []).append((bool(condicao), descricao))
    print(("  OK    " if condicao else "  FALHA ") + descricao)


def sql(consulta, *params):
    con = sqlite3.connect(fake_oracle.DB)
    con.execute("PRAGMA foreign_keys = ON")
    r = con.execute(consulta, params).fetchall()
    con.commit()
    con.close()
    return r


def pdf(nome="doc.pdf"):
    return (io.BytesIO(b"%PDF-1.4 teste"), nome)


def imagem(nome="foto.png"):
    return (io.BytesIO(b"\x89PNG teste"), nome)


def entrar(cliente, email, password):
    return cliente.post("/login", data={"email": email, "password": password})


def texto(r):
    return r.get_data(as_text=True)


def criar_conta(cliente, nome, bi, email, password="segredo123", foto=False):
    dados = {"nome": nome, "bi": bi, "data_nascimento": "1999-01-01", "email": email,
             "password": password, "confirmar": password, "bi_comprovativo": pdf("bi.pdf")}
    if foto:
        dados["foto"] = imagem()
    return cliente.post("/CriaUtilizador", data=dados, content_type="multipart/form-data")


def link_do_ultimo_email():
    return re.search(r"http\S+", emails[-1].body).group(0).split("localhost", 1)[1]


def submeter(cliente, nota_hab="15", nota_crit="14", n_hab=1):
    dados = {"criterio_id": ["1", "2", "3"]}
    for i in range(1, n_hab + 1):
        dados.update({f"grau_{i}": "Licenciatura", f"instituicao_{i}": "ISEL", f"curso_{i}": "Informática",
                      f"ano_conclusao_{i}": "2021", f"nota_final_{i}": nota_hab, f"comprovativo_hab_{i}": pdf()})
    for c in ("1", "2", "3"):
        dados[f"nota_criterio_{c}"] = nota_crit
        dados[f"comprovativo_{c}"] = pdf()
    return cliente.post("/submissao-candidatura", data=dados, content_type="multipart/form-data")


anonimo = app.test_client()
maria = app.test_client()       # candidata nova (registo pelo formulário)
rui = app.test_client()         # candidato de teste (já existe na BD)
docente = app.test_client()     # docente da comissão da edição atual


# =====================================================================
print("\nRF01 — Registo na plataforma")
# =====================================================================
R = "RF01 Registo"
r = anonimo.get("/FormCriaAluno")
verifica(R, r.status_code == 200 and "bi_comprovativo" in texto(r), "o formulário de registo abre")

r = anonimo.post("/CriaUtilizador", data={"nome": "", "bi": "12", "data_nascimento": "2015-01-01",
                 "email": "x", "password": "1", "confirmar": "2"}, content_type="multipart/form-data")
t = texto(r)
verifica(R, r.status_code == 400, "dados inválidos são recusados")
verifica(R, "8 dígitos" in t and "18 anos" in t and "E-mail inválido" in t and "8 caracteres" in t
         and "não coincidem" in t and "PDF" in t, "mostra os erros de cada campo")
verifica(R, sql("SELECT COUNT(*) FROM UTILIZADOR WHERE email = 'x'")[0][0] == 0, "nada é gravado com dados inválidos")

r = criar_conta(anonimo, "Maria Nova", "33333333", "Maria@Exemplo.pt", foto=True)
verifica(R, r.status_code == 200 and "Verifique o seu e-mail" in texto(r), "registo válido pede a confirmação do e-mail")
u = sql("SELECT bi, nome, email, bi_comprovativo, foto, email_verificado FROM UTILIZADOR WHERE email = 'maria@exemplo.pt'")
verifica(R, u and u[0][0] == 33333333 and u[0][3] == "comprovativos/bi_33333333.pdf" and u[0][4] == "33333333.png",
         "guarda o BI, o caminho do comprovativo e a foto")
verifica(R, os.path.exists(os.path.join(PASTA, "src", "private", "comprovativos", "bi_33333333.pdf")),
         "o PDF fica na pasta privada")
verifica(R, sql("SELECT password FROM UTILIZADOR WHERE email = 'maria@exemplo.pt'")[0][0].startswith("scrypt:"),
         "a palavra-passe fica em hash")
verifica(R, sql("SELECT t.tipo FROM UTILIZADOR u JOIN UTILIZADOR_TIPO ut ON u.id_utilizador = ut.id_utilizador "
                "JOIN TIPO t ON ut.id_tipo = t.id_tipo WHERE u.email = 'maria@exemplo.pt'") == [("Candidato",)],
         "a conta nova fica com o tipo Candidato")

r = criar_conta(anonimo, "Outra", "33333333", "outra@exemplo.pt")
verifica(R, r.status_code == 400, "BI repetido é recusado")
r = criar_conta(anonimo, "Outra", "55555555", "maria@exemplo.pt")
verifica(R, r.status_code == 400, "e-mail repetido é recusado")

# e-mail de confirmação
verifica(R, len(emails) == 1 and "15 minutos" in emails[0].body, "envia o e-mail de confirmação (15 minutos)")
r = entrar(maria, "maria@exemplo.pt", "segredo123")
verifica(R, r.status_code == 401 and "Confirme" in texto(r), "não entra antes de confirmar o e-mail")
link = link_do_ultimo_email()
r = anonimo.get(link)
verifica(R, r.status_code == 302 and "login-page" in r.location, "o link confirma a conta")
verifica(R, sql("SELECT email_verificado, token FROM UTILIZADOR WHERE email = 'maria@exemplo.pt'")[0] ==
         (1, re.search(r"token=(\d+)", link).group(1)), "conta confirmada e o token fica guardado")
r = anonimo.get(link)
verifica(R, r.status_code == 400, "o link não confirma duas vezes")

criar_conta(anonimo, "Expira", "66666666", "expira@exemplo.pt")
sql("UPDATE UTILIZADOR SET token_expira = '2020-01-01 00:00:00' WHERE email = 'expira@exemplo.pt'")
r = anonimo.get(link_do_ultimo_email())
verifica(R, r.status_code == 400, "link expirado é recusado")

Server.mail.send = lambda msg: (_ for _ in ()).throw(RuntimeError("SMTP em baixo"))
r = criar_conta(anonimo, "Sem Mail", "77777777", "semmail@exemplo.pt")
verifica(R, r.status_code == 400 and sql("SELECT COUNT(*) FROM UTILIZADOR WHERE email = 'semmail@exemplo.pt'")[0][0] == 0,
         "se o e-mail falhar, a conta não fica gravada")
Server.mail.send = lambda msg: emails.append(msg)


# =====================================================================
print("\nRF02 — Autenticação")
# =====================================================================
R = "RF02 Autenticação"
r = entrar(anonimo, "maria@exemplo.pt", "errada")
verifica(R, r.status_code == 401, "palavra-passe errada é recusada")
r = entrar(anonimo, "ninguem@exemplo.pt", "segredo123")
verifica(R, r.status_code == 401, "e-mail inexistente é recusado")
r = entrar(maria, "MARIA@exemplo.pt", "segredo123")
verifica(R, r.status_code == 302 and r.location.endswith("/candidato"), "candidato entra (e-mail sem distinguir maiúsculas)")
r = entrar(docente, "docente@enidh.pt", "docente123")
verifica(R, r.status_code == 302 and r.location.endswith("/docente"), "membro da comissão entra na área do docente")
verifica(R, "Administração" in texto(docente.get("/docente")) and "Ranking" in texto(docente.get("/docente")),
         "a navbar mostra os links dos tipos do utilizador")
entrar(rui, "candidato@enidh.pt", "candidato123")

# proteção das páginas
verifica(R, "/login-page" in anonimo.get("/docente").location, "sem sessão não abre páginas privadas")
verifica(R, maria.get("/login-page").status_code == 302, "com sessão não volta ao login")
verifica(R, maria.get("/docente").location.endswith("/candidato"), "candidato não entra na área do docente")
verifica(R, maria.get("/admin").location.endswith("/candidato"), "candidato não entra na área do admin")
verifica(R, maria.get("/docente/candidaturas").status_code == 403, "candidato não acede aos dados do docente (AJAX)")
anonimo2 = app.test_client()
entrar(anonimo2, "maria@exemplo.pt", "segredo123")
anonimo2.get("/logout")
verifica(R, "/login-page" in anonimo2.get("/candidato").location, "terminar sessão funciona")


# =====================================================================
print("\nRF03 — Submissão de candidatura")
# =====================================================================
R = "RF03 Submissão"
r = maria.get("/candidato")
verifica(R, "Inserir candidatura" in texto(r), "candidato sem candidatura vê o botão")
r = maria.get("/candidatura")
verifica(R, r.status_code == 200 and "modelo-habilitacao" in texto(r), "o formulário de submissão abre")
r = maria.get("/buscardadoscandidatura")
verifica(R, [c["designacao"] for c in r.get_json()] == ["Experiência profissional", "Certificações", "Carta de motivação"],
         "mostra os critérios definidos pela comissão para a edição")

r = maria.post("/submissao-candidatura", data={"criterio_id": ["1"]}, content_type="multipart/form-data")
verifica(R, r.status_code == 400 and "pelo menos uma habilitação" in texto(r), "sem habilitações é recusada")
r = submeter(maria, nota_hab="25")
verifica(R, r.status_code == 400 and "entre 0 e 20" in texto(r), "nota fora de 0 a 20 é recusada")
r = submeter(maria, nota_crit="")
verifica(R, r.status_code == 400 and "Critérios" in texto(r), "critérios por preencher são recusados")
verifica(R, sql("SELECT COUNT(*) FROM CANDIDATURA")[0][0] == 0, "nada é gravado com dados inválidos")

sql("UPDATE EDICAO SET data_inicio_candidatura = '2019-01-01 00:00:00', data_fim_candidatura = '2020-01-01 00:00:00'")
r = maria.post("/submissao-candidatura", data={}, content_type="multipart/form-data")
r2 = maria.get("/candidatura")
verifica(R, "erro=" in r2.location, "fora do período de candidaturas não deixa submeter")
sql("UPDATE EDICAO SET data_inicio_candidatura = '2026-09-01 00:00:00', data_fim_candidatura = '2099-01-31 23:59:59'")

r = submeter(maria, nota_hab="15", n_hab=2)
verifica(R, r.status_code == 302 and "aviso" in r.location, "submissão válida")
verifica(R, sql("SELECT estado FROM CANDIDATURA WHERE id_candidatura = 1") == [("Submetida",)], "fica no estado Submetida")
verifica(R, sql("SELECT COUNT(*), MIN(comprovativo) FROM CRITERIO_CANDIDATURA WHERE id_candidatura = 1")[0] ==
         (3, "comprovativos/cand1_crit1.pdf"), "guarda as notas e os comprovativos dos critérios")
verifica(R, maria.get("/candidatura").status_code == 302, "não deixa submeter duas candidaturas")
verifica(R, docente.get("/candidatura").status_code == 302, "quem não é candidato não submete")

submeter(rui, nota_hab="8")          # Rui não cumpre a nota mínima (10)


# =====================================================================
print("\nRF04 — Gestão de habilitações")
# =====================================================================
R = "RF04 Habilitações"
verifica(R, sql("SELECT COUNT(*) FROM HABILITACAO WHERE id_candidatura = 1")[0][0] == 2,
         "uma candidatura guarda várias habilitações")
verifica(R, sql("SELECT grau, instituicao, curso, ano_conclusao, nota_final, comprovativo FROM HABILITACAO "
                "WHERE id_candidatura = 1 ORDER BY id_habilitacao")[0] ==
         (1, "ISEL", "Informática", 2021, 15, "comprovativos/cand1_hab1.pdf"), "guarda todos os dados de cada habilitação")
verifica(R, "btn-add-habilitacao" in texto(rui.get("/candidato")) or "btn-add-habilitacao" in open(os.path.join(PASTA, "src", "templates", "InserirCandidatura.html"), encoding="utf-8").read(),
         "o formulário tem o botão para adicionar habilitações")


# =====================================================================
print("\nRF06 — Requisitos de admissão e critérios (por edição)")
# =====================================================================
R = "RF06 Requisitos e critérios"
j = docente.get("/docente/criterios/dados").get_json()
verifica(R, j["ano_letivo"] == "2026/2027" and len(j["criterios"]) == 3 and j["nota_minima"] == 10,
         "o docente vê os critérios e a nota mínima da edição da sua comissão")
r = docente.post("/docente/criterio", data={"designacao": "Entrevista", "peso": "20"})
verifica(R, "aviso" in r.location and sql("SELECT peso, id_edicao FROM CRITERIO WHERE designacao = 'Entrevista'") == [(20, 1)],
         "insere critério com peso na edição")
r = docente.post("/docente/criterio", data={"id_criterio": "4", "designacao": "Entrevista final", "peso": "25"})
verifica(R, sql("SELECT designacao, peso FROM CRITERIO WHERE id_criterio = 4") == [("Entrevista final", 25)], "altera critério")
verifica(R, "erro" in docente.post("/docente/criterio", data={"designacao": "X", "peso": "150"}).location, "peso fora de 0 a 100 é recusado")
verifica(R, "erro" in docente.post("/docente/criterio", data={"designacao": "Certificações", "peso": "10"}).location, "critério repetido é recusado")
r = docente.post("/docente/requisito", data={"nota_minima": "12"})
verifica(R, sql("SELECT nota_minima FROM EDICAO WHERE id_edicao = 1") == [(12,)], "define a nota mínima de admissão")
verifica(R, "erro" in docente.post("/docente/requisito", data={"nota_minima": "30"}).location, "nota mínima fora de 0 a 20 é recusada")
docente.post("/docente/requisito", data={"nota_minima": "10"})
sql("DELETE FROM CRITERIO WHERE id_criterio = 4")

# docente de outra comissão não mexe nesta edição
sql("INSERT INTO EDICAO VALUES (2, '2025/2026', 5, 10, '2025-09-01 00:00:00', '2026-01-31 00:00:00', '2026-02-01 00:00:00', '2026-02-15 00:00:00')")
sql("INSERT INTO COMISSAO VALUES (2, 'Comissão 2025/2026', 2)")
from werkzeug.security import generate_password_hash
sql("INSERT INTO UTILIZADOR (id_utilizador, bi, nome, data_nascimento, email, password, id_comissao, email_verificado, bi_comprovativo) "
    "VALUES (90, 90909090, 'Outro Docente', '1975-01-01', 'outro@enidh.pt', ?, 2, 1, 'x.pdf')", generate_password_hash("outro12345"))
sql("INSERT INTO UTILIZADOR_TIPO VALUES (2, 90)")
outro = app.test_client()
entrar(outro, "outro@enidh.pt", "outro12345")
verifica(R, outro.get("/docente/criterios/dados").get_json()["criterios"] == [], "docente de outra comissão não vê estes critérios")
outro.post("/docente/criterio", data={"id_criterio": "1", "designacao": "Alterado", "peso": "1"})
verifica(R, sql("SELECT designacao FROM CRITERIO WHERE id_criterio = 1") == [("Experiência profissional",)],
         "docente de outra comissão não altera estes critérios")


# =====================================================================
print("\nRF08 — Avaliação de candidaturas")
# =====================================================================
R = "RF08 Avaliação"
lista = docente.get("/docente/candidaturas?estado=por_avaliar").get_json()
verifica(R, [c["id_candidatura"] for c in lista] == [1, 2], "o docente vê as candidaturas por avaliar da sua edição")
verifica(R, outro.get("/docente/candidaturas?estado=por_avaliar").get_json() == [], "docente de outra comissão não as vê")
j = docente.get("/docente/candidatura/dados?id_cand=1").get_json()
verifica(R, j["candidatura"]["nome"] == "Maria Nova" and len(j["habilitacoes"]) == 2 and len(j["criterios"]) == 3,
         "vê os dados da candidatura")
r = docente.get("/docente/comprovativo/" + j["habilitacoes"][0]["comprovativo"])
verifica(R, r.status_code == 200 and r.data.startswith(b"%PDF"), "abre os comprovativos PDF")
verifica(R, docente.get("/docente/comprovativo/../Server.py").status_code == 404, "não deixa abrir ficheiros fora da pasta privada")
verifica(R, maria.get("/docente/comprovativo/" + j["habilitacoes"][0]["comprovativo"]).status_code == 302,
         "candidatos não abrem comprovativos")
verifica(R, outro.get("/docente/candidatura/dados?id_cand=1").status_code == 404, "docente de outra comissão não vê a candidatura")

verifica(R, "erro" in docente.post("/docente/avaliar?id_cand=1", data={"pontuacao": "21"}).location, "pontuação fora de 0 a 20 é recusada")
r = docente.post("/docente/avaliar?id_cand=1", data={"pontuacao": "17.5", "comentario": "Bom percurso."})
verifica(R, sql("SELECT pontuacao, comentario, id_utilizador FROM AVALIACAO WHERE id_candidatura = 1") == [(17.5, "Bom percurso.", 1)],
         "regista pontuação e comentário")
verifica(R, sql("SELECT estado FROM CANDIDATURA WHERE id_candidatura = 1") == [("Avaliada",)], "a candidatura passa a Avaliada")
verifica(R, [c["id_candidatura"] for c in docente.get("/docente/candidaturas?estado=avaliadas").get_json()] == [1],
         "aparece nas avaliadas do docente")
docente.post("/docente/avaliar?id_cand=1", data={"pontuacao": "18", "comentario": "Revisto."})
verifica(R, sql("SELECT COUNT(*), MAX(pontuacao) FROM AVALIACAO WHERE id_candidatura = 1")[0] == (1, 18),
         "o docente pode alterar a sua avaliação")
docente.post("/docente/avaliar?id_cand=2", data={"pontuacao": "14", "comentario": ""})


# =====================================================================
print("\nRF07 — Proposta de ranking e lista à parte")
# =====================================================================
R = "RF07 Proposta de ranking"
t = texto(docente.get("/docente/ranking"))
verifica(R, "Proposta automática" in t, "o sistema mostra a proposta automática")
verifica(R, t.index("Maria Nova") < t.index("Lista à parte") < t.index("Rui Candidato"),
         "quem cumpre fica na seriação; quem não cumpre fica na lista à parte")
r = docente.post("/docente/publicar?tipo=provisoria")
verifica(R, "aviso" in r.location, "gera a lista provisória")
verifica(R, sql("SELECT tipo FROM LISTA ORDER BY tipo") == [(1,), (3,)], "cria a seriação (tipo 1) e a lista à parte (tipo 3)")
verifica(R, sql("SELECT c.estado FROM CANDIDATURA c ORDER BY c.id_candidatura") == [("Admitido",), ("Em análise",)],
         "quem não cumpre não é eliminado nem seriado: fica Em análise")
verifica(R, sql("SELECT COUNT(*) FROM CANDIDATURA")[0][0] == 2, "nenhuma candidatura é apagada")


# =====================================================================
print("\nRF05 — Consulta do estado da candidatura")
# =====================================================================
R = "RF05 Consulta do estado"
t = texto(maria.get("/candidato"))
verifica(R, "Admitido" in t and "Seriação provisória" in t and "1º" in t and "18" in t, "o candidato vê estado, lista, posição e pontuação")
t = texto(rui.get("/candidato"))
verifica(R, "Em análise" in t and "Lista à parte" in t, "o candidato da lista à parte vê o seu estado")


# =====================================================================
print("\nRF09 — Ajuste manual da seriação e decisão sobre a lista à parte")
# =====================================================================
R = "RF09 Ajuste manual"
r = docente.post("/docente/decidir?id_cand=2", data={"decisao": "Incluir"})
verifica(R, "aviso" in r.location and sql("SELECT l.tipo, p.numero FROM POSICAO p JOIN LISTA l ON p.id_lista = l.id_lista "
                                           "WHERE p.id_candidatura = 2") == [(1, 2)],
         "a comissão inclui um candidato da lista à parte na seriação")
r = docente.post("/docente/ajustar?id_cand=2", data={"posicao": "1"})
verifica(R, sql("SELECT p.id_candidatura FROM POSICAO p JOIN LISTA l ON p.id_lista = l.id_lista "
                "WHERE l.tipo = 1 ORDER BY p.numero") == [(2,), (1,)], "a comissão muda a posição de um candidato")
verifica(R, "erro" in docente.post("/docente/ajustar?id_cand=2", data={"posicao": "9"}).location, "posição inexistente é recusada")
verifica(R, "erro" in outro.post("/docente/ajustar?id_cand=2", data={"posicao": "2"}).location
         and sql("SELECT p.id_candidatura FROM POSICAO p JOIN LISTA l ON p.id_lista = l.id_lista WHERE l.tipo = 1 ORDER BY p.numero") == [(2,), (1,)],
         "docente de outra comissão não ajusta esta lista")


# =====================================================================
print("\nRF11 — Submissão de reclamação")
# =====================================================================
R = "RF11 Reclamação"
verifica(R, "Apresentar reclamação" in texto(maria.get("/candidato")), "o candidato vê o formulário dentro do prazo")
verifica(R, "erro" in maria.post("/reclamacao", data={"comentario": ""}).location, "reclamação vazia é recusada")
r = maria.post("/reclamacao", data={"comentario": "Discordo da posição."})
verifica(R, "aviso" in r.location and sql("SELECT estado, comentario FROM RECLAMACAO") == [("Pendente", "Discordo da posição.")],
         "submete a reclamação")
verifica(R, "erro" in maria.post("/reclamacao", data={"comentario": "Outra"}).location, "só uma reclamação por candidatura")
sql("UPDATE EDICAO SET data_inicio_reclamacao = '2099-01-01 00:00:00', data_fim_reclamacao = '2099-02-01 00:00:00' WHERE id_edicao = 1")
verifica(R, "erro" in rui.post("/reclamacao", data={"comentario": "Fora do prazo"}).location, "fora do prazo é recusada")
sql("UPDATE EDICAO SET data_inicio_reclamacao = '2026-12-01 00:00:00', data_fim_reclamacao = '2099-02-15 23:59:59' WHERE id_edicao = 1")


# =====================================================================
print("\nRF12/RF13 — Gestão de reclamações e atualização de resultados")
# =====================================================================
R = "RF12 Gestão de reclamações"
t = texto(docente.get("/docente/reclamacoes"))
verifica(R, "Discordo da posição." in t and "Maria Nova" in t, "a comissão vê as reclamações da sua edição")
verifica(R, "erro" in docente.post("/docente/reclamacao?id_rec=1", data={"decisao": "Deferida", "resposta": ""}).location,
         "resposta vazia é recusada")
r = docente.post("/docente/reclamacao?id_rec=1", data={"decisao": "Deferida", "resposta": "Tem razão, foi revisto."})
verifica(R, sql("SELECT estado, resposta FROM RECLAMACAO") == [("Deferida", "Tem razão, foi revisto.")], "responde e decide")
t = texto(maria.get("/candidato"))
verifica(R, "Deferida" in t and "Tem razão, foi revisto." in t, "o candidato vê a resposta")

R = "RF13 Atualização de resultados"
docente.post("/docente/ajustar?id_cand=1", data={"posicao": "1"})
verifica(R, sql("SELECT p.id_candidatura FROM POSICAO p JOIN LISTA l ON p.id_lista = l.id_lista "
                "WHERE l.tipo = 1 ORDER BY p.numero") == [(1,), (2,)], "a reclamação pode reordenar a seriação")
verifica(R, "1º" in texto(maria.get("/candidato")), "o candidato vê a nova posição")


# =====================================================================
print("\nRF10 — Publicação da lista definitiva")
# =====================================================================
R = "RF10 Lista definitiva"
r = docente.post("/docente/publicar?tipo=definitiva")
verifica(R, "erro" in r.location and sql("SELECT tipo FROM LISTA ORDER BY tipo") == [(1,), (3,)],
         "antes do fim das reclamações não publica")
sql("UPDATE EDICAO SET data_fim_reclamacao = '2026-12-02 00:00:00' WHERE id_edicao = 1")

# um candidato por decidir na lista à parte bloqueia a definitiva
sql("UPDATE HABILITACAO SET nota_final = 5 WHERE id_candidatura = 2")
con = sqlite3.connect(fake_oracle.DB); con.execute("PRAGMA foreign_keys = ON")
con.execute("DELETE FROM LISTA"); con.commit(); con.close()
docente.post("/docente/publicar?tipo=provisoria")
r = docente.post("/docente/publicar?tipo=definitiva")
verifica(R, "erro" in r.location, "com candidatos Em análise não publica")
docente.post("/docente/decidir?id_cand=2", data={"decisao": "Excluir"})
verifica(R, sql("SELECT estado FROM CANDIDATURA WHERE id_candidatura = 2") == [("Excluído",)], "a comissão pode excluir da lista à parte")

id_prov = sql("SELECT id_lista FROM LISTA WHERE tipo = 1")[0][0]
r = docente.post("/docente/publicar?tipo=definitiva")
verifica(R, "aviso" in r.location, "depois do prazo e sem pendentes publica")
verifica(R, sql("SELECT id_lista, tipo FROM LISTA WHERE id_lista = ?", id_prov) == [(id_prov, 2)],
         "a definitiva é a mesma lista com o tipo atualizado")
verifica(R, "Seriação definitiva" in texto(maria.get("/candidato")), "o candidato vê a lista definitiva")
verifica(R, "erro" in docente.post("/docente/publicar?tipo=provisoria").location
         and "erro" in docente.post("/docente/ajustar?id_cand=1", data={"posicao": "1"}).location,
         "depois da definitiva não se mexe na lista")


# =====================================================================
print("\nRNF — Robustez")
# =====================================================================
R = "RNF Robustez"
for pagina in ["/", "/login-page", "/FormCriaAluno"]:
    verifica(R, anonimo.get(pagina).status_code == 200, f"página pública {pagina} abre")
for pagina in ["/docente", "/docente/criterios", "/docente/ranking", "/docente/reclamacoes", "/admin"]:
    verifica(R, docente.get(pagina).status_code == 200, f"página {pagina} abre")
verifica(R, docente.get("/docente/candidatura?id_cand=abc").status_code == 302, "id inválido no endereço não dá erro")

import oracledb
original = fake_oracle.modulo.connectOracle
Server.connectOracle = lambda: (_ for _ in ()).throw(oracledb.OperationalError("DPY-6005"))
r = docente.get("/docente/ranking")
verifica(R, r.status_code == 503 and "Base de dados indisponível" in texto(r), "BD em baixo mostra uma página e não o erro")
verifica(R, docente.get("/docente/candidaturas").status_code == 503, "BD em baixo no AJAX devolve 503")
Server.connectOracle = original


# =====================================================================
#  RESUMO
# =====================================================================
print("\n" + "=" * 64)
print(f"{'Requisito':<34}{'Verificações':>14}{'Resultado':>14}")
print("-" * 64)
total_falhas = 0
for requisito in sorted(resultados, key=lambda r: (r.startswith("RNF"), int(re.search(r"\d+", r).group()) if re.search(r"\d+", r) else 0)):
    lista = resultados[requisito]
    falhas = sum(1 for ok, _ in lista if not ok)
    total_falhas += falhas
    print(f"{requisito:<34}{len(lista):>14}{('OK' if falhas == 0 else f'{falhas} FALHA(S)'):>14}")
print("-" * 64)
print("Não implementados (por decisão): justificação dos ajustes e histórico de decisões.")
print("=" * 64)
print("TODOS OS TESTES PASSARAM" if total_falhas == 0 else f"{total_falhas} VERIFICAÇÃO(ÕES) FALHARAM")

shutil.rmtree(PASTA, ignore_errors=True)
sys.exit(1 if total_falhas else 0)
