#
# Importar as bibliotecas necessárias
from flask import Flask, jsonify, redirect, send_file, send_from_directory, request, render_template, session, url_for
from flask_mail import Mail, Message
from werkzeug.security import check_password_hash, generate_password_hash
import logging
import secrets
import re
import os
from datetime import date, datetime
from pathlib import Path
from src.Utils_DB import connectOracle
import oracledb

DATA_DIR = Path(__file__).resolve().parent / "private"
PROFILE_DIR = Path(__file__).resolve().parent / "static" / "images" / "profile"

# Estes padrões são usados pelo JS e pela validação Python.
REGEXES = {
    "bi": r"^[0-9]{8}$",
    "email": r"^[A-Za-z0-9._%+\x2D]+@[A-Za-z0-9.\x2D]+\.[A-Za-z]{2,}$",
    "extensao_foto": r"^\.(jpg|jpeg|png|gif|webp)$"
}

# tipos de lista (coluna LISTA.tipo)
LISTA_PROVISORIA = 1   # seriação provisória
LISTA_DEFINITIVA = 2   # a mesma lista, depois do fim das reclamações (só muda o tipo)
LISTA_A_PARTE = 3      # candidatos que não cumprem os requisitos

#
# Flask application object (app) no contexto do módulo Python currente
#
app = Flask(__name__)
app.url_map.strict_slashes = False
app.config['TEMPLATES_AUTO_RELOAD'] = True

#
# Ativar o nível de log para debug
#
logging.basicConfig(level=logging.DEBUG)

# atributos necessários para permitir o envio de emails para o utilizador
app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", 587))
app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
app.config["MAIL_USE_SSL"] = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER", app.config["MAIL_USERNAME"])
app.secret_key = os.getenv("SECRET_KEY", "chave-de-desenvolvimento")
mail = Mail(app)


# =====================================================================
#  FUNÇÕES AUXILIARES
# =====================================================================

def temTipo(tipo):
    return tipo in session.get("tipos", [])


def paginaInicial():
    # página inicial conforme o tipo do utilizador
    if temTipo("Candidato"):
        return url_for("paginaCandidato")
    if temTipo("Docente"):
        return url_for("paginaDocente")
    if temTipo("Admin"):
        return url_for("paginaAdmin")
    return url_for("getRoot")


def proximoId(cursor, tabela, coluna):
    cursor.execute(f"SELECT NVL(MAX({coluna}), 0) + 1 FROM {tabela}")
    return cursor.fetchone()[0]


def anoLetivoAtual():
    # De setembro a dezembro -> ano/ano+1 ; de janeiro a agosto -> ano-1/ano
    hoje = date.today()
    if hoje.month >= 9:
        return f"{hoje.year}/{hoje.year + 1}"
    return f"{hoje.year - 1}/{hoje.year}"


def notaValida(valor):
    try:
        return 0 <= float(valor) <= 20
    except ValueError:
        return False


def edicaoDocente(cursor):
    # edição ligada à comissão do docente:
    # (id_edicao, ano_letivo, vagas, nota_minima, data_inicio_reclamacao, data_fim_reclamacao)
    cursor.execute(
        "SELECT e.id_edicao, e.ano_letivo, e.vagas, e.nota_minima, "
        "e.data_inicio_reclamacao, e.data_fim_reclamacao FROM EDICAO e "
        "JOIN COMISSAO co ON co.id_edicao = e.id_edicao "
        "JOIN UTILIZADOR d ON d.id_comissao = co.id_comissao "
        "WHERE d.id_utilizador = :id_docente",
        {"id_docente": session["id_user"]})
    return cursor.fetchone()


def verificarCandidatura(cursor):
    """Devolve (id_edicao, erro). Se erro for None, o candidato pode submeter."""
    cursor.execute("SELECT COUNT(*) FROM CANDIDATURA WHERE id_utilizador = :id_utilizador",
                   {"id_utilizador": session["id_user"]})
    if cursor.fetchone()[0] > 0:
        return None, "Já submeteu uma candidatura."

    cursor.execute(
        "SELECT id_edicao, data_inicio_candidatura, data_fim_candidatura FROM EDICAO WHERE ano_letivo = :ano",
        {"ano": anoLetivoAtual()})
    edicao = cursor.fetchone()
    if edicao is None or not edicao[1] <= datetime.now() <= edicao[2]:
        return None, "O período de candidaturas não está aberto."

    return edicao[0], None


def calcularRanking(cursor, edicao):
    """Proposta automática da edição. Devolve (seriacao, aParte).
    Requisito: ter pelo menos uma habilitação com nota >= nota mínima da edição.
    Pontuação: avaliação do docente; se ainda não houver, média ponderada dos critérios.
    seriacao: cumprem o requisito, ordenados pela pontuação.
    aParte:   não cumprem o requisito (não são eliminados nem seriados).
    Cada linha: (id_candidatura, nome, pontuacao)"""
    id_edicao, nota_minima = edicao[0], edicao[3]

    cursor.execute(
        "SELECT c.id_candidatura, u.nome FROM CANDIDATURA c "
        "JOIN UTILIZADOR u ON c.id_utilizador = u.id_utilizador WHERE c.id_edicao = :id_edicao",
        {"id_edicao": id_edicao})
    candidaturas = cursor.fetchall()

    seriacao = []
    aParte = []
    for id_cand, nome in candidaturas:
        cursor.execute(
            "SELECT COUNT(*) FROM HABILITACAO WHERE id_candidatura = :id_cand AND nota_final >= :nota_minima",
            {"id_cand": id_cand, "nota_minima": nota_minima})
        cumpre = cursor.fetchone()[0] > 0

        cursor.execute("SELECT AVG(pontuacao) FROM AVALIACAO WHERE id_candidatura = :id_cand",
                       {"id_cand": id_cand})
        pontuacao = cursor.fetchone()[0]

        if pontuacao is None:
            cursor.execute(
                "SELECT SUM(cc.peso_criterio * cr.peso) / NULLIF(SUM(cr.peso), 0) "
                "FROM CRITERIO_CANDIDATURA cc JOIN CRITERIO cr ON cc.id_criterio = cr.id_criterio "
                "WHERE cc.id_candidatura = :id_cand", {"id_cand": id_cand})
            pontuacao = cursor.fetchone()[0] or 0

        linha = (id_cand, nome, round(float(pontuacao), 2))
        if cumpre:
            seriacao.append(linha)
        else:
            aParte.append(linha)

    seriacao.sort(key=lambda l: l[2], reverse=True)
    aParte.sort(key=lambda l: l[2], reverse=True)
    return seriacao, aParte


def idLista(cursor, id_edicao, tipo):
    # id da lista publicada de um tipo (ou None se ainda não foi publicada)
    cursor.execute("SELECT id_lista FROM LISTA WHERE id_edicao = :id_edicao AND tipo = :tipo",
                   {"id_edicao": id_edicao, "tipo": tipo})
    linha = cursor.fetchone()
    return linha[0] if linha else None


def candidatosDaLista(cursor, id_lista):
    # ids das candidaturas de uma lista, pela ordem da posição
    cursor.execute("SELECT id_candidatura FROM POSICAO WHERE id_lista = :id_lista ORDER BY numero",
                   {"id_lista": id_lista})
    return [linha[0] for linha in cursor.fetchall()]


def renumerarLista(cursor, id_lista, ids, vagas=None):
    # grava a nova ordem da lista; na seriação (vagas indicadas) atualiza também o estado
    for numero, id_cand in enumerate(ids, 1):
        cursor.execute("UPDATE POSICAO SET numero = :numero WHERE id_lista = :id_lista AND id_candidatura = :id_cand",
                       {"numero": numero, "id_lista": id_lista, "id_cand": id_cand})
        if vagas is not None:
            cursor.execute("UPDATE CANDIDATURA SET estado = :estado WHERE id_candidatura = :id_cand",
                           {"estado": "Admitido" if numero <= vagas else "Suplente", "id_cand": id_cand})


# =====================================================================
#  PROTEÇÃO CENTRAL DAS ROTAS
# =====================================================================

# páginas que se podem abrir sem sessão
PAGINAS_PUBLICAS = ["getRoot", "loginPage", "login", "FormCriaAluno", "criarUtilizador",
                    "validarAlunoEmail", "static", "getFavicon"]

# páginas que quem já tem sessão não deve abrir
PAGINAS_SEM_SESSAO = ["loginPage", "login", "FormCriaAluno", "criarUtilizador"]


@app.before_request
def verificarSessao():
    temSessao = "id_user" in session

    if temSessao and request.endpoint in PAGINAS_SEM_SESSAO:
        return redirect(paginaInicial())

    if not temSessao and request.endpoint not in PAGINAS_PUBLICAS:
        return redirect(url_for("loginPage"))


# erro na base de dados (ex.: o Oracle ainda está a arrancar):
# mostra uma página com uma mensagem em vez do erro do servidor; o erro fica no log
@app.errorhandler(oracledb.Error)
def erroBaseDados(erro):
    logging.exception("Erro na base de dados")
    if request.path.startswith(("/docente/candidaturas", "/docente/criterios/dados",
                                "/docente/candidatura/dados", "/buscardadoscandidatura")):
        return jsonify([]), 503
    return render_template("ErroBD.html"), 503


# =====================================================================
#  PÁGINAS GERAIS, REGISTO E LOGIN
# =====================================================================

@app.route('/')
def getRoot():
    if "id_user" in session:
        return redirect(paginaInicial())
    return render_template("index.html")


@app.route('/favicon.ico')
def getFavicon():
    return send_file("./static/images/favicon.ico", as_attachment=True, max_age=1)


@app.route('/login-page')
def loginPage():
    return render_template('LoginPage.html')


@app.route('/login', methods=['POST'])
def login():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id_utilizador, password, nome, foto, email_verificado "
                "FROM UTILIZADOR WHERE LOWER(email) = LOWER(:email)",
                {"email": email})
            row = cursor.fetchone()

            if not row or not check_password_hash(row[1], password):
                return render_template("LoginPage.html", erro="E-mail ou palavra-passe incorretos."), 401

            if row[4] != 1:
                return render_template("LoginPage.html", erro="Confirme o seu e-mail antes de iniciar sessão."), 401

            cursor.execute(
                "SELECT t.tipo FROM TIPO t JOIN UTILIZADOR_TIPO ut ON t.id_tipo = ut.id_tipo "
                "WHERE ut.id_utilizador = :id_utilizador",
                {"id_utilizador": row[0]})
            tipos = [linha[0] for linha in cursor.fetchall()]

    session.permanent = request.form.get("remember") == "on"   # "Lembrar-me"
    session["id_user"] = row[0]
    session["email"] = email.lower()
    session["nome"] = row[2]
    session["foto"] = row[3]
    session["tipos"] = tipos
    return redirect(paginaInicial())


@app.route('/logout')
def logoutdata():
    session.clear()
    return redirect(url_for("getRoot"))


@app.route("/FormCriaAluno", methods=["GET"])
def FormCriaAluno():
    return render_template("FormCriaAlunoT.html", erros=[])


@app.route("/CriaUtilizador", methods=["POST"])
def criarUtilizador():
    nome = request.form.get("nome", "").strip()
    bi = request.form.get("bi", "").strip()
    data_nascimento = request.form.get("data_nascimento", "")
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirmar = request.form.get("confirmar", "")
    comprovativo = request.files.get("bi_comprovativo")
    foto = request.files.get("foto")

    # ---------- Validação (igual à do JS) ----------
    erros = []
    if nome == "":
        erros.append("O nome é obrigatório.")
    if not re.fullmatch(REGEXES["bi"], bi):
        erros.append("O BI/CC deve ter 8 dígitos.")
    if not comprovativo or not comprovativo.filename.lower().endswith(".pdf"):
        erros.append("Anexe o comprovativo do BI/CC em PDF.")
    if foto and foto.filename and not re.fullmatch(REGEXES["extensao_foto"], Path(foto.filename).suffix, re.IGNORECASE):
        erros.append("A foto deve ser jpg, jpeg, png, gif ou webp.")
    try:
        if (date.today() - date.fromisoformat(data_nascimento)).days < 18 * 365:
            erros.append("Tem de ter pelo menos 18 anos.")
    except ValueError:
        erros.append("Data de nascimento inválida.")
    if not re.fullmatch(REGEXES["email"], email):
        erros.append("E-mail inválido.")
    if len(password) < 8:
        erros.append("A palavra-passe deve ter pelo menos 8 caracteres.")
    if password != confirmar:
        erros.append("As palavras-passe não coincidem.")

    if erros:
        return render_template("FormCriaAlunoT.html", erros=erros), 400

    # ---------- Inserção ----------
    token = f"{secrets.randbelow(1_000_000):06d}"
    pdf = f"comprovativos/bi_{bi}.pdf"
    nomeFoto = f"{bi}{Path(foto.filename).suffix.lower()}" if foto and foto.filename else None

    try:
        with connectOracle() as connection:
            with connection.cursor() as cursor:
                # apaga contas que não foram confirmadas a tempo
                cursor.execute("DELETE FROM UTILIZADOR WHERE email_verificado = 0 AND token_expira < SYSTIMESTAMP")

                id_utilizador = proximoId(cursor, "UTILIZADOR", "id_utilizador")
                cursor.execute(
                    "INSERT INTO UTILIZADOR (id_utilizador, bi, nome, data_nascimento, email, password, "
                    "email_verificado, token, token_expira, bi_comprovativo, foto) "
                    "VALUES (:id_utilizador, :bi, :nome, TO_DATE(:data_nascimento, 'YYYY-MM-DD'), :email, :password, "
                    "0, :token, SYSTIMESTAMP + INTERVAL '15' MINUTE, :pdf, :foto)",
                    {"id_utilizador": id_utilizador,
                     "bi": int(bi),
                     "nome": nome,
                     "data_nascimento": data_nascimento,
                     "email": email,
                     "password": generate_password_hash(password),
                     "token": token,
                     "pdf": pdf,
                     "foto": nomeFoto})

                cursor.execute(
                    "INSERT INTO UTILIZADOR_TIPO (id_tipo, id_utilizador) "
                    "SELECT id_tipo, :id_utilizador FROM TIPO WHERE tipo = 'Candidato'",
                    {"id_utilizador": id_utilizador})

                # e-mail de confirmação: se falhar, nada fica gravado (não há commit)
                link = url_for("validarAlunoEmail", token=token, email=email, _external=True)
                mail.send(Message(
                    subject="Confirme a sua conta",
                    recipients=[email],
                    body=(f"Olá {nome},\n\n"
                          f"Para confirmar a sua conta abra este link:\n{link}\n\n"
                          "O link expira em 15 minutos.")))

                (DATA_DIR / "comprovativos").mkdir(parents=True, exist_ok=True)
                comprovativo.save(DATA_DIR / pdf)
                if nomeFoto:
                    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
                    foto.save(PROFILE_DIR / nomeFoto)

                connection.commit()

    except Exception:
        logging.exception("Erro ao criar utilizador")
        return render_template("FormCriaAlunoT.html", erros=[
            "Não foi possível criar a conta. O BI ou o e-mail já podem estar registados, "
            "ou o e-mail de confirmação não pôde ser enviado."]), 400

    return render_template("AutenticationCode.html", email=email)


@app.route('/verificar')
def validarAlunoEmail():
    token = request.args.get("token", "")
    email = request.args.get("email", "")

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            # o link só funciona dentro do prazo e enquanto a conta não estiver confirmada
            cursor.execute(
                "UPDATE UTILIZADOR SET email_verificado = 1 "
                "WHERE token = :token AND LOWER(email) = LOWER(:email) "
                "AND email_verificado = 0 AND token_expira > SYSTIMESTAMP",
                {"token": token, "email": email})
            confirmado = cursor.rowcount == 1
            connection.commit()

    if not confirmado:
        return render_template("AutenticationCode.html",
                               erro="O link é inválido ou já expirou. Crie a conta novamente."), 400

    return redirect(url_for("loginPage", aviso="Conta confirmada. Já pode iniciar sessão."))


# =====================================================================
#  CANDIDATO
# =====================================================================

@app.route('/candidato')
def paginaCandidato():
    candidatura = None
    posicao = None
    reclamacao = None
    podeReclamar = False

    if temTipo("Candidato"):
        with connectOracle() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT c.id_candidatura, c.estado, e.ano_letivo, "
                    "e.data_inicio_reclamacao, e.data_fim_reclamacao, c.data_submissao "
                    "FROM CANDIDATURA c JOIN EDICAO e ON c.id_edicao = e.id_edicao "
                    "WHERE c.id_utilizador = :id_utilizador",
                    {"id_utilizador": session["id_user"]})
                candidatura = cursor.fetchone()

                if candidatura:
                    # posição na lista publicada mais recente (a definitiva tem o tipo maior)
                    cursor.execute(
                        "SELECT p.numero, p.pontuacao_final, l.tipo FROM POSICAO p "
                        "JOIN LISTA l ON p.id_lista = l.id_lista "
                        "WHERE p.id_candidatura = :id_cand ORDER BY l.tipo DESC",
                        {"id_cand": candidatura[0]})
                    posicao = cursor.fetchone()

                    cursor.execute(
                        "SELECT estado, comentario, resposta FROM RECLAMACAO WHERE id_candidatura = :id_cand",
                        {"id_cand": candidatura[0]})
                    reclamacao = cursor.fetchone()

                    podeReclamar = (posicao is not None
                                    and posicao[2] in (LISTA_PROVISORIA, LISTA_A_PARTE)
                                    and reclamacao is None
                                    and candidatura[3] <= datetime.now() <= candidatura[4])

    return render_template("PaginaCandidato.html", candidatura=candidatura, posicao=posicao,
                           reclamacao=reclamacao, podeReclamar=podeReclamar)


@app.route('/candidatura')
def inserirCan():
    if not temTipo("Candidato"):
        return redirect(paginaInicial())

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            id_edicao, erro = verificarCandidatura(cursor)

    if erro:
        return redirect(url_for("paginaCandidato", erro=erro))
    return render_template("InserirCandidatura.html", erros=[])


@app.route('/buscardadoscandidatura')
def procuraCandidatura():
    # critérios da edição do ano letivo atual
    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT c.id_criterio, e.ano_letivo, c.designacao, c.peso "
                "FROM CRITERIO c JOIN EDICAO e ON c.id_edicao = e.id_edicao "
                "WHERE e.ano_letivo = :ano_letivo ORDER BY c.id_criterio",
                {"ano_letivo": anoLetivoAtual()})
            columns = [col[0].lower() for col in cursor.description]
            linhas = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return jsonify(linhas)


@app.route('/submissao-candidatura', methods=['POST'])
def guardarCandidatura():
    if not temTipo("Candidato"):
        return redirect(paginaInicial())

    habilitacoes = [c.split("_")[1] for c in request.form if c.startswith("grau_")]
    criterios = request.form.getlist("criterio_id")

    # ---------- Validação (igual à do JS) ----------
    erros = []
    if not habilitacoes:
        erros.append("Adicione pelo menos uma habilitação.")

    for i, n in enumerate(habilitacoes, 1):
        if any(request.form.get(f"{c}_{n}", "").strip() == "" for c in ["grau", "instituicao", "curso", "ano_conclusao"]):
            erros.append(f"{i}ª Habilitação: preencha todos os campos.")
        if not notaValida(request.form.get(f"nota_final_{n}", "")):
            erros.append(f"{i}ª Habilitação: a nota deve estar entre 0 e 20.")
        ficheiro = request.files.get(f"comprovativo_hab_{n}")
        if not ficheiro or ficheiro.filename == "":
            erros.append(f"{i}ª Habilitação: anexe o comprovativo.")

    for id_crit in criterios:
        if not notaValida(request.form.get(f"nota_criterio_{id_crit}", "")):
            erros.append("Critérios: as notas devem estar entre 0 e 20.")
        ficheiro = request.files.get(f"comprovativo_{id_crit}")
        if not ficheiro or ficheiro.filename == "":
            erros.append("Critérios: anexe todos os comprovativos.")

    if erros:
        return render_template("InserirCandidatura.html", erros=erros), 400

    # ---------- Inserção ----------
    pasta = DATA_DIR / "comprovativos"
    pasta.mkdir(parents=True, exist_ok=True)
    graus = {"Licenciatura": 1, "Pós-Graduação": 2, "Mestrado": 3}

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            id_edicao, erro = verificarCandidatura(cursor)
            if erro:
                return redirect(url_for("paginaCandidato", erro=erro))

            # 1) candidatura
            id_cand = proximoId(cursor, "CANDIDATURA", "id_candidatura")
            cursor.execute(
                "INSERT INTO CANDIDATURA (id_candidatura, estado, data_submissao, id_utilizador, id_edicao) "
                "VALUES (:id_cand, 'Submetida', SYSTIMESTAMP, :id_utilizador, :id_edicao)",
                {"id_cand": id_cand, "id_utilizador": session["id_user"], "id_edicao": id_edicao})

            # 2) habilitações
            for n in habilitacoes:
                pdf = f"comprovativos/cand{id_cand}_hab{n}.pdf"
                request.files[f"comprovativo_hab_{n}"].save(DATA_DIR / pdf)

                cursor.execute(
                    "INSERT INTO HABILITACAO (id_habilitacao, grau, instituicao, curso, ano_conclusao, "
                    "comprovativo, nota_final, id_candidatura) "
                    "VALUES (:id_hab, :grau, :inst, :curso, :ano, :pdf, :nota, :id_cand)",
                    {"id_hab": proximoId(cursor, "HABILITACAO", "id_habilitacao"),
                     "grau": graus[request.form[f"grau_{n}"]],
                     "inst": request.form[f"instituicao_{n}"],
                     "curso": request.form[f"curso_{n}"],
                     "ano": int(request.form[f"ano_conclusao_{n}"]),
                     "pdf": pdf,
                     "nota": float(request.form[f"nota_final_{n}"]),
                     "id_cand": id_cand})

            # 3) critérios
            for id_crit in criterios:
                pdf = f"comprovativos/cand{id_cand}_crit{id_crit}.pdf"
                request.files[f"comprovativo_{id_crit}"].save(DATA_DIR / pdf)

                cursor.execute(
                    "INSERT INTO CRITERIO_CANDIDATURA (id_criterio, id_candidatura, peso_criterio, comprovativo) "
                    "VALUES (:id_crit, :id_cand, :nota, :pdf)",
                    {"id_crit": int(id_crit), "id_cand": id_cand,
                     "nota": float(request.form[f"nota_criterio_{id_crit}"]),
                     "pdf": pdf})

            connection.commit()

    return redirect(url_for("paginaCandidato", aviso="Candidatura submetida com sucesso."))


@app.route('/reclamacao', methods=['POST'])
def submeterReclamacao():
    if not temTipo("Candidato"):
        return redirect(paginaInicial())

    comentario = request.form.get("comentario", "").strip()
    if comentario == "" or len(comentario) > 500:
        return redirect(url_for("paginaCandidato", erro="A reclamação deve ter entre 1 e 500 caracteres."))

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT c.id_candidatura FROM CANDIDATURA c JOIN EDICAO e ON c.id_edicao = e.id_edicao "
                "WHERE c.id_utilizador = :id_utilizador "
                "AND SYSTIMESTAMP BETWEEN e.data_inicio_reclamacao AND e.data_fim_reclamacao",
                {"id_utilizador": session["id_user"]})
            candidatura = cursor.fetchone()
            if candidatura is None:
                return redirect(url_for("paginaCandidato", erro="Fora do prazo de reclamações."))

            cursor.execute("SELECT COUNT(*) FROM RECLAMACAO WHERE id_candidatura = :id_cand",
                           {"id_cand": candidatura[0]})
            if cursor.fetchone()[0] > 0:
                return redirect(url_for("paginaCandidato", erro="Já submeteu uma reclamação."))

            cursor.execute(
                "INSERT INTO RECLAMACAO (id_reclamacao, data_submissao, estado, comentario, id_candidatura) "
                "VALUES (:id_rec, SYSDATE, 'Pendente', :comentario, :id_cand)",
                {"id_rec": proximoId(cursor, "RECLAMACAO", "id_reclamacao"),
                 "comentario": comentario, "id_cand": candidatura[0]})
            connection.commit()

    return redirect(url_for("paginaCandidato", aviso="Reclamação submetida."))


# =====================================================================
#  DOCENTE — CANDIDATURAS E AVALIAÇÃO
# =====================================================================

@app.route('/docente')
def paginaDocente():
    if not temTipo("Docente"):
        return redirect(paginaInicial())
    return render_template("PaginaDocente.html")


@app.route('/docente/candidaturas')
def candidaturasDocente():
    if not temTipo("Docente"):
        return jsonify([]), 403

    estado = request.args.get("estado", "por_avaliar")

    # candidaturas da edição ligada à comissão do docente
    sql = ("SELECT c.id_candidatura, u.nome, c.data_submissao, {pontuacao}, u.foto "
           "FROM CANDIDATURA c "
           "JOIN UTILIZADOR u ON c.id_utilizador = u.id_utilizador "
           "JOIN COMISSAO co ON co.id_edicao = c.id_edicao "
           "JOIN UTILIZADOR d ON d.id_comissao = co.id_comissao "
           "{avaliacao} "
           "WHERE d.id_utilizador = :id_docente {filtro} "
           "ORDER BY c.data_submissao")

    if estado == "avaliadas":
        # só as avaliadas por este docente
        sql = sql.format(
            pontuacao="a.pontuacao",
            avaliacao="JOIN AVALIACAO a ON a.id_candidatura = c.id_candidatura AND a.id_utilizador = :id_docente",
            filtro="")
    else:
        # ainda sem nenhuma avaliação
        sql = sql.format(
            pontuacao="NULL",
            avaliacao="",
            filtro="AND NOT EXISTS (SELECT 1 FROM AVALIACAO a WHERE a.id_candidatura = c.id_candidatura)")

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, {"id_docente": session["id_user"]})
            candidaturas = [
                {"id_candidatura": linha[0],
                 "nome": linha[1],
                 "data_submissao": linha[2].strftime("%d/%m/%Y"),
                 "pontuacao": linha[3],
                 "foto": linha[4]}
                for linha in cursor.fetchall()
            ]

    return jsonify(candidaturas)


@app.route('/docente/candidatura')
def paginaAvaliar():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    id_cand = request.args.get("id_cand", "")
    if not id_cand.isdigit():
        return redirect(url_for("paginaDocente"))

    return render_template("AvaliarCandidatura.html", id_cand=id_cand)


@app.route('/docente/candidatura/dados')
def dadosCandidatura():
    if not temTipo("Docente"):
        return jsonify({}), 403

    id_cand = request.args.get("id_cand", "")
    if not id_cand.isdigit():
        return jsonify({}), 404

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return jsonify({}), 404

            # só candidaturas da edição da comissão do docente
            cursor.execute(
                "SELECT u.nome, u.email, c.estado, u.bi_comprovativo "
                "FROM CANDIDATURA c JOIN UTILIZADOR u ON c.id_utilizador = u.id_utilizador "
                "WHERE c.id_candidatura = :id_cand AND c.id_edicao = :id_edicao",
                {"id_cand": id_cand, "id_edicao": edicao[0]})
            c = cursor.fetchone()
            if c is None:
                return jsonify({}), 404

            cursor.execute(
                "SELECT grau, instituicao, curso, ano_conclusao, nota_final, comprovativo "
                "FROM HABILITACAO WHERE id_candidatura = :id_cand", {"id_cand": id_cand})
            habilitacoes = [{"grau": h[0], "instituicao": h[1], "curso": h[2],
                             "ano_conclusao": h[3], "nota_final": h[4], "comprovativo": h[5]}
                            for h in cursor.fetchall()]

            cursor.execute(
                "SELECT cr.designacao, cr.peso, cc.peso_criterio, cc.comprovativo "
                "FROM CRITERIO_CANDIDATURA cc JOIN CRITERIO cr ON cc.id_criterio = cr.id_criterio "
                "WHERE cc.id_candidatura = :id_cand", {"id_cand": id_cand})
            criterios = [{"designacao": l[0], "peso": l[1], "nota": l[2], "comprovativo": l[3]}
                         for l in cursor.fetchall()]

            # avaliação deste docente (se já existir)
            cursor.execute(
                "SELECT pontuacao, comentario FROM AVALIACAO "
                "WHERE id_candidatura = :id_cand AND id_utilizador = :id_docente",
                {"id_cand": id_cand, "id_docente": session["id_user"]})
            a = cursor.fetchone()
            avaliacao = {"pontuacao": a[0], "comentario": a[1]} if a else None

    return jsonify({
        "candidatura": {"nome": c[0], "email": c[1], "estado": c[2], "bi_comprovativo": c[3]},
        "habilitacoes": habilitacoes,
        "criterios": criterios,
        "avaliacao": avaliacao
    })


@app.route('/docente/avaliar', methods=['POST'])
def avaliarCandidatura():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    id_cand = request.args.get("id_cand", "")
    if not id_cand.isdigit():
        return redirect(url_for("paginaDocente"))

    comentario = request.form.get("comentario", "").strip()
    try:
        pontuacao = float(request.form.get("pontuacao", ""))
        if not 0 <= pontuacao <= 20 or len(comentario) > 500:
            raise ValueError
    except ValueError:
        return redirect(url_for("paginaAvaliar", id_cand=id_cand,
                                erro="A pontuação deve estar entre 0 e 20 e o comentário ter até 500 caracteres."))

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            # a candidatura tem de ser da edição do docente
            edicao = edicaoDocente(cursor)
            cursor.execute("SELECT COUNT(*) FROM CANDIDATURA WHERE id_candidatura = :id_cand AND id_edicao = :id_edicao",
                           {"id_cand": id_cand, "id_edicao": edicao[0] if edicao else -1})
            if cursor.fetchone()[0] == 0:
                return redirect(url_for("paginaDocente"))

            # não pode avaliar se outro docente já avaliou
            cursor.execute(
                "SELECT COUNT(*) FROM AVALIACAO WHERE id_candidatura = :id_cand AND id_utilizador <> :id_docente",
                {"id_cand": id_cand, "id_docente": session["id_user"]})
            if cursor.fetchone()[0] > 0:
                return redirect(url_for("paginaAvaliar", id_cand=id_cand,
                                        erro="Esta candidatura já foi avaliada por outro docente."))

            cursor.execute(
                "SELECT id_avaliacao FROM AVALIACAO "
                "WHERE id_candidatura = :id_cand AND id_utilizador = :id_docente",
                {"id_cand": id_cand, "id_docente": session["id_user"]})
            existente = cursor.fetchone()

            if existente:
                # já tinha avaliado: altera
                cursor.execute(
                    "UPDATE AVALIACAO SET pontuacao = :pontuacao, comentario = :comentario "
                    "WHERE id_avaliacao = :id_av",
                    {"pontuacao": pontuacao, "comentario": comentario, "id_av": existente[0]})
            else:
                # primeira avaliação: insere
                cursor.execute(
                    "INSERT INTO AVALIACAO (id_avaliacao, pontuacao, comentario, id_utilizador, id_candidatura) "
                    "VALUES (:id_av, :pontuacao, :comentario, :id_docente, :id_cand)",
                    {"id_av": proximoId(cursor, "AVALIACAO", "id_avaliacao"), "pontuacao": pontuacao,
                     "comentario": comentario, "id_docente": session["id_user"], "id_cand": id_cand})

            cursor.execute(
                "UPDATE CANDIDATURA SET estado = 'Avaliada' WHERE id_candidatura = :id_cand AND estado = 'Submetida'",
                {"id_cand": id_cand})
            connection.commit()

    return redirect(url_for("paginaDocente"))


@app.route('/docente/comprovativo/<path:nome>')
def abrirComprovativo(nome):
    if not temTipo("Docente"):
        return redirect(paginaInicial())
    return send_from_directory(DATA_DIR, nome)


# =====================================================================
#  DOCENTE — CRITÉRIOS E REQUISITO DE ADMISSÃO
# =====================================================================

@app.route('/docente/criterios')
def paginaCriterios():
    if not temTipo("Docente"):
        return redirect(paginaInicial())
    return render_template("CriteriosDocente.html")


@app.route('/docente/criterios/dados')
def dadosCriterios():
    if not temTipo("Docente"):
        return jsonify({}), 403

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return jsonify({"ano_letivo": "", "nota_minima": "", "criterios": []})

            cursor.execute(
                "SELECT id_criterio, designacao, peso FROM CRITERIO "
                "WHERE id_edicao = :id_edicao ORDER BY id_criterio",
                {"id_edicao": edicao[0]})
            criterios = [{"id_criterio": l[0], "designacao": l[1], "peso": l[2]}
                         for l in cursor.fetchall()]

    return jsonify({"ano_letivo": edicao[1], "nota_minima": edicao[3], "criterios": criterios})


@app.route('/docente/criterio', methods=['POST'])
def guardarCriterio():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    id_criterio = request.form.get("id_criterio")
    designacao = request.form.get("designacao", "").strip()
    try:
        peso = float(request.form.get("peso", ""))
        if designacao == "" or not 0 <= peso <= 100:
            raise ValueError
    except ValueError:
        return redirect(url_for("paginaCriterios", erro="Preencha a designação e um peso entre 0 e 100."))

    try:
        with connectOracle() as connection:
            with connection.cursor() as cursor:
                edicao = edicaoDocente(cursor)
                if edicao is None:
                    return redirect(url_for("paginaDocente", erro="Este docente não está associado a nenhuma comissão."))

                if id_criterio:
                    # alterar (só se o critério for da edição do docente)
                    cursor.execute(
                        "UPDATE CRITERIO SET designacao = :designacao, peso = :peso "
                        "WHERE id_criterio = :id_criterio AND id_edicao = :id_edicao",
                        {"designacao": designacao, "peso": peso,
                         "id_criterio": int(id_criterio), "id_edicao": edicao[0]})
                else:
                    # inserir
                    cursor.execute(
                        "INSERT INTO CRITERIO (id_criterio, designacao, peso, id_edicao) "
                        "VALUES (:id_criterio, :designacao, :peso, :id_edicao)",
                        {"id_criterio": proximoId(cursor, "CRITERIO", "id_criterio"),
                         "designacao": designacao, "peso": peso, "id_edicao": edicao[0]})

                connection.commit()
    except Exception:
        logging.exception("Erro ao guardar critério")
        return redirect(url_for("paginaCriterios", erro="Já existe um critério com essa designação."))

    return redirect(url_for("paginaCriterios", aviso="Critério guardado."))


@app.route('/docente/requisito', methods=['POST'])
def guardarRequisito():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    nota_minima = request.form.get("nota_minima", "")
    if not notaValida(nota_minima):
        return redirect(url_for("paginaCriterios", erro="A nota mínima deve estar entre 0 e 20."))

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return redirect(url_for("paginaDocente", erro="Este docente não está associado a nenhuma comissão."))
            cursor.execute("UPDATE EDICAO SET nota_minima = :nota WHERE id_edicao = :id_edicao",
                           {"nota": float(nota_minima), "id_edicao": edicao[0]})
            connection.commit()

    return redirect(url_for("paginaCriterios", aviso="Requisito de admissão guardado."))


# =====================================================================
#  DOCENTE — RANKING E PUBLICAÇÃO DAS LISTAS
# =====================================================================

@app.route('/docente/ranking')
def paginaRanking():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return redirect(url_for("paginaDocente", erro="Este docente não está associado a nenhuma comissão."))

            # proposta automática do sistema
            seriacao, aParte = calcularRanking(cursor, edicao)

            # listas publicadas da edição: (tipo, numero, id_candidatura, nome, pontuacao, estado)
            cursor.execute(
                "SELECT l.tipo, p.numero, c.id_candidatura, u.nome, p.pontuacao_final, c.estado "
                "FROM POSICAO p JOIN LISTA l ON p.id_lista = l.id_lista "
                "JOIN CANDIDATURA c ON p.id_candidatura = c.id_candidatura "
                "JOIN UTILIZADOR u ON c.id_utilizador = u.id_utilizador "
                "WHERE l.id_edicao = :id_edicao ORDER BY l.tipo, p.numero",
                {"id_edicao": edicao[0]})
            linhas = cursor.fetchall()
            listaSeriacao = [l[1:] for l in linhas if l[0] in (LISTA_PROVISORIA, LISTA_DEFINITIVA)]
            listaParte = [l[1:] for l in linhas if l[0] == LISTA_A_PARTE]

            cursor.execute("SELECT tipo, data_publicacao FROM LISTA WHERE id_edicao = :id_edicao",
                           {"id_edicao": edicao[0]})
            publicadas = dict(cursor.fetchall())

    return render_template("Ranking.html", edicao=edicao, seriacao=seriacao, aParte=aParte,
                           listaSeriacao=listaSeriacao, listaParte=listaParte, publicadas=publicadas,
                           definitiva=LISTA_DEFINITIVA in publicadas,
                           fimReclamacoes=datetime.now() > edicao[5])


@app.route('/docente/publicar', methods=['POST'])
def publicarListas():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    tipo = request.args.get("tipo", "provisoria")

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return redirect(url_for("paginaDocente", erro="Este docente não está associado a nenhuma comissão."))
            id_edicao, vagas = edicao[0], edicao[2]

            if idLista(cursor, id_edicao, LISTA_DEFINITIVA):
                return redirect(url_for("paginaRanking", erro="A lista definitiva já foi publicada."))

            if tipo == "definitiva":
                # a definitiva é a mesma lista: só muda o tipo
                if datetime.now() <= edicao[5]:
                    return redirect(url_for("paginaRanking",
                                            erro="Só pode publicar a lista definitiva depois do fim do prazo de reclamações."))
                id_seriacao = idLista(cursor, id_edicao, LISTA_PROVISORIA)
                if id_seriacao is None:
                    return redirect(url_for("paginaRanking", erro="Gere primeiro a lista provisória."))

                cursor.execute(
                    "SELECT COUNT(*) FROM POSICAO p JOIN LISTA l ON p.id_lista = l.id_lista "
                    "JOIN CANDIDATURA c ON p.id_candidatura = c.id_candidatura "
                    "WHERE l.id_edicao = :id_edicao AND l.tipo = :tipo AND c.estado = 'Em análise'",
                    {"id_edicao": id_edicao, "tipo": LISTA_A_PARTE})
                if cursor.fetchone()[0] > 0:
                    return redirect(url_for("paginaRanking", erro="Decida primeiro todos os candidatos da lista à parte."))

                cursor.execute("UPDATE LISTA SET tipo = :tipo, data_publicacao = SYSTIMESTAMP WHERE id_lista = :id_lista",
                               {"tipo": LISTA_DEFINITIVA, "id_lista": id_seriacao})

            else:
                # provisória: gera a seriação e a lista à parte a partir da proposta automática
                # (substitui as anteriores, incluindo os ajustes manuais)
                cursor.execute("DELETE FROM LISTA WHERE id_edicao = :id_edicao AND tipo IN (:t1, :t2)",
                               {"id_edicao": id_edicao, "t1": LISTA_PROVISORIA, "t2": LISTA_A_PARTE})

                seriacao, aParte = calcularRanking(cursor, edicao)

                for tipoLista, linhas in ((LISTA_PROVISORIA, seriacao), (LISTA_A_PARTE, aParte)):
                    id_lista = proximoId(cursor, "LISTA", "id_lista")
                    cursor.execute(
                        "INSERT INTO LISTA (id_lista, tipo, data_publicacao, id_edicao) "
                        "VALUES (:id_lista, :tipo, SYSTIMESTAMP, :id_edicao)",
                        {"id_lista": id_lista, "tipo": tipoLista, "id_edicao": id_edicao})

                    for numero, (id_cand, nome, pontuacao) in enumerate(linhas, 1):
                        cursor.execute(
                            "INSERT INTO POSICAO (id_posicao, numero, pontuacao_final, id_candidatura, id_lista) "
                            "VALUES (:id_pos, :numero, :pontuacao, :id_cand, :id_lista)",
                            {"id_pos": proximoId(cursor, "POSICAO", "id_posicao"), "numero": numero,
                             "pontuacao": pontuacao, "id_cand": id_cand, "id_lista": id_lista})

                        if tipoLista == LISTA_PROVISORIA:
                            estado = "Admitido" if numero <= vagas else "Suplente"
                        else:
                            estado = "Em análise"
                        cursor.execute("UPDATE CANDIDATURA SET estado = :estado WHERE id_candidatura = :id_cand",
                                       {"estado": estado, "id_cand": id_cand})

            connection.commit()

    return redirect(url_for("paginaRanking", aviso="Lista publicada."))


@app.route('/docente/ajustar', methods=['POST'])
def ajustarSeriacao():
    # muda a posição de um candidato na seriação provisória publicada
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    id_cand = request.args.get("id_cand", "")
    posicao = request.form.get("posicao", "").strip()
    if not id_cand.isdigit() or not posicao.isdigit() or int(posicao) < 1:
        return redirect(url_for("paginaRanking", erro="Indique uma posição válida."))

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return redirect(url_for("paginaDocente", erro="Este docente não está associado a nenhuma comissão."))

            id_lista = idLista(cursor, edicao[0], LISTA_PROVISORIA)
            if id_lista is None:
                return redirect(url_for("paginaRanking", erro="Só pode ajustar a lista provisória (gere-a primeiro)."))

            ids = candidatosDaLista(cursor, id_lista)
            if int(id_cand) not in ids or int(posicao) > len(ids):
                return redirect(url_for("paginaRanking", erro="Indique uma posição entre 1 e " + str(len(ids)) + "."))

            ids.remove(int(id_cand))
            ids.insert(int(posicao) - 1, int(id_cand))
            renumerarLista(cursor, id_lista, ids, vagas=edicao[2])
            connection.commit()

    return redirect(url_for("paginaRanking", aviso="Seriação ajustada."))


@app.route('/docente/decidir', methods=['POST'])
def decidirRequisito():
    # decisão da comissão sobre um candidato da lista à parte
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    id_cand = request.args.get("id_cand", "")
    decisao = request.form.get("decisao", "")
    if not id_cand.isdigit() or decisao not in ("Incluir", "Excluir"):
        return redirect(url_for("paginaRanking", erro="Escolha a decisão."))

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            if edicao is None:
                return redirect(url_for("paginaDocente", erro="Este docente não está associado a nenhuma comissão."))

            id_seriacao = idLista(cursor, edicao[0], LISTA_PROVISORIA)
            id_parte = idLista(cursor, edicao[0], LISTA_A_PARTE)
            if id_seriacao is None or id_parte is None:
                return redirect(url_for("paginaRanking", erro="Só pode decidir enquanto a lista for provisória."))

            idsParte = candidatosDaLista(cursor, id_parte)
            if int(id_cand) not in idsParte:
                return redirect(url_for("paginaRanking"))

            if decisao == "Incluir":
                # passa da lista à parte para o fim da seriação
                cursor.execute("UPDATE POSICAO SET id_lista = :id_seriacao "
                               "WHERE id_lista = :id_parte AND id_candidatura = :id_cand",
                               {"id_seriacao": id_seriacao, "id_parte": id_parte, "id_cand": id_cand})
                idsSeriacao = candidatosDaLista(cursor, id_seriacao)
                idsSeriacao.remove(int(id_cand))
                idsSeriacao.append(int(id_cand))
                renumerarLista(cursor, id_seriacao, idsSeriacao, vagas=edicao[2])

                idsParte.remove(int(id_cand))
                renumerarLista(cursor, id_parte, idsParte)
            else:
                cursor.execute("UPDATE CANDIDATURA SET estado = 'Excluído' WHERE id_candidatura = :id_cand",
                               {"id_cand": id_cand})

            connection.commit()

    return redirect(url_for("paginaRanking", aviso="Decisão guardada."))


# =====================================================================
#  DOCENTE — RECLAMAÇÕES
# =====================================================================

@app.route('/docente/reclamacoes')
def paginaReclamacoes():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            edicao = edicaoDocente(cursor)
            cursor.execute(
                "SELECT r.id_reclamacao, u.nome, r.comentario, r.estado, r.resposta, "
                "c.id_candidatura, r.data_submissao "
                "FROM RECLAMACAO r JOIN CANDIDATURA c ON r.id_candidatura = c.id_candidatura "
                "JOIN UTILIZADOR u ON c.id_utilizador = u.id_utilizador "
                "WHERE c.id_edicao = :id_edicao ORDER BY r.id_reclamacao",
                {"id_edicao": edicao[0] if edicao else -1})
            reclamacoes = cursor.fetchall()

    return render_template("ReclamacoesDocente.html", reclamacoes=reclamacoes)


@app.route('/docente/reclamacao', methods=['POST'])
def decidirReclamacao():
    if not temTipo("Docente"):
        return redirect(paginaInicial())

    id_rec = request.args.get("id_rec", "")
    decisao = request.form.get("decisao", "")
    resposta = request.form.get("resposta", "").strip()
    if not id_rec.isdigit() or decisao not in ("Deferida", "Indeferida") or resposta == "" or len(resposta) > 500:
        return redirect(url_for("paginaReclamacoes", erro="Escolha a decisão e escreva uma resposta (até 500 caracteres)."))

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE RECLAMACAO SET estado = :decisao, resposta = :resposta WHERE id_reclamacao = :id_rec",
                {"decisao": decisao, "resposta": resposta, "id_rec": id_rec})
            connection.commit()

    return redirect(url_for("paginaReclamacoes", aviso="Resposta guardada."))


# =====================================================================
#  ADMIN
# =====================================================================

@app.route('/admin')
def paginaAdmin():
    if not temTipo("Admin"):
        return redirect(paginaInicial())

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT u.nome, u.email, u.email_verificado, "
                "LISTAGG(t.tipo, ', ') WITHIN GROUP (ORDER BY t.tipo) "
                "FROM UTILIZADOR u "
                "LEFT JOIN UTILIZADOR_TIPO ut ON u.id_utilizador = ut.id_utilizador "
                "LEFT JOIN TIPO t ON ut.id_tipo = t.id_tipo "
                "GROUP BY u.id_utilizador, u.nome, u.email, u.email_verificado ORDER BY u.nome")
            utilizadores = cursor.fetchall()

    return render_template("PaginaAdmin.html", utilizadores=utilizadores)
