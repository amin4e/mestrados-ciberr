#
# Importar as bibliotecas necessárias
from flask import Flask, jsonify, redirect, send_file, request, render_template, session, url_for
from flask_mail import Mail, Message
from werkzeug.security import check_password_hash
import logging
import secrets
import json
import re
import os
from pathlib import Path
from src.Utils_DB import (connectMySQL, connectPostgreSQL, connectOracle)

DATA_DIR = Path(__file__).resolve().parent / "private"
PROFILE_DIR = Path(__file__).resolve().parent / "static" / "images" / "profile"



# Estes padrões são usados pelo template HTML e pela validação Python.
REGEXES = {
    "numero": r"^[1-9][0-9]{3}$",
    "nome": r"^[A-Za-zÀ-ÖØ-öø-ÿ]+(?:[ '\x2D][A-Za-zÀ-ÖØ-öø-ÿ]+)*$",
    "sobrenome": r"^[A-Za-zÀ-ÖØ-öø-ÿ]+(?:[ '\x2D][A-Za-zÀ-ÖØ-öø-ÿ]+)*$",
    "telefone": r"^\+351 9[0-9]{8}$",
    "email": r"^[A-Za-z0-9._%+\x2D]+@[A-Za-z0-9.\x2D]+\.[A-Za-z]{2,}$",
    "nif": r"^[1-4][0-9]{8}$",
    "origem": r"^(file|MySQL|PostgreSQL|Oracle)$",
    "extensao_foto": r"^\.(jpg|jpeg|png|gif|webp)$"
}

#
# Flask application object (app) no contexto do módulo Python currente
#
app = Flask(__name__)
app.url_map.strict_slashes = False

app.config[ 'TEMPLATES_AUTO_RELOAD' ] = True

#
# Ativar o nível de log para debug
#
logging.basicConfig( level=logging.DEBUG )

# atributos necessários para permitir o envio de emails para o utilizador
app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", 587))
app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
app.config["MAIL_USE_SSL"] = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER", app.config["MAIL_USERNAME"])
app.secret_key=os.getenv("SECRET_KEY")
mail=Mail(app)

def loadData(fName):
    logging.debug( f"Loading data from {fName}..." )
    try:
        with open( fName, encoding='utf-8') as f:
            data = json.load( f )
        f.close()
    except Exception:
        logging.exception("Erro ao abrir ficheiro")

    return data

def saveData(fName, data):
    logging.debug( f"Saving data to {fName}..." )

    data_json = json.dumps( data, indent=4)

    with open( fName, "w", encoding='utf-8') as f:
        f.write( data_json )
    f.close()

    return data


def guardarAlunoFicheiro(aluno):
    alunos = loadData(ficheiroDados)
    
    for alunoExistente in alunos:
        if alunoExistente["numero"] == aluno["numero"]:
            raise ValueError("Já existe um aluno com esse número.")
        if alunoExistente["nif"] == aluno["nif"]:
            raise ValueError("Já existe um aluno com esse NIF.")

    alunos.append(aluno)
    saveData(ficheiroDados, alunos)
    
#variavel global para indentificar o ficheiro persistente
ficheiroDados = DATA_DIR / "dados-alunos.json"


def loadDataOracle():
    logging.debug( f"Loading data from Oracle..." )

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT numero, nif, nome, sobrenome, telefone, email, foto_perfil "
                "FROM alunos ORDER BY numero"
            )
            columns = [column[0].lower() for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

def nifValido(nif):
    if not re.fullmatch(REGEXES["nif"], nif):
        return False

    soma = 0
    for posicao in range(8):
        soma += int(nif[posicao]) * (9 - posicao)

    resto = soma % 11
    digitoControlo = 0 if resto < 2 else 11 - resto
    return int(nif[8]) == digitoControlo

def validarAluno(dados, foto):
    erros = []
    campos = [
        ("numero", "Número", REGEXES["numero"]),
        ("nome", "Nome", REGEXES["nome"]),
        ("sobrenome", "Sobrenome", REGEXES["sobrenome"]),
        ("telefone", "Telemóvel", REGEXES["telefone"]),
        ("email", "E-mail", REGEXES["email"]),
        ("origem", "Local de gravação", REGEXES["origem"])
    ]

    for nomeCampo, rotulo, padrao in campos:
        if not re.fullmatch(padrao, dados.get(nomeCampo, "")):
            erros.append(f"{rotulo}: valor inválido.")

    nif = dados.get("nif", "")
    if not nifValido(nif):
        erros.append("NIF inválido ou com dígito de controlo incorreto.")

    if foto and foto.filename:
        extensao = Path(foto.filename).suffix
        if not re.fullmatch(REGEXES["extensao_foto"], extensao, re.IGNORECASE):
            erros.append("A foto deve ter extensão jpg, jpeg, png, gif ou webp.")

    return erros
  
#guardar alunos via oracle 
def guardarAlunoBaseDados(origem, aluno):
  
    if(origem == "Oracle"):
        with connectOracle() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO alunos (numero, nif, nome, sobrenome, telefone,palavrapasse,email,foto_perfil,confirmado,cod) "
                    "VALUES (:numero, :nif, :nome, :sobrenome, :telefone, :email, :foto_perfil, :confirmado, :cod)",
                    aluno
                    )
                connection.commit()


def getListaAlunos(source):
    logging.debug( f"Getting student list from {source}..." )
    ficheiroDados = DATA_DIR / "dados-alunos.json"
    if (source == "Oracle"):
            return loadDataOracle()
    elif (source == "file"):
            return loadData(ficheiroDados)
    else:
        logging.debug(f"Não foi possível obter a lista de alunos")

#
# Adicionar o tratamento das rotas / e /static e /static/
#
# Redirecionar para a página de index (/static/index.html)
#
@app.route('/')
@app.route('/static')
def getRoot():
    logging.debug( f"Route / called..." )
    return redirect( "/static/index.html", code=302 )

@app.route('/login-page')
def loginPage():
    return render_template('LoginPage.html')

@app.route('/logindataFile', methods=['POST'])
def loginFile():
    if request.method == 'POST':
        email= request.form.get("email")
        password = request.form.get("password")
        row = None
        ficheiroDados = DATA_DIR / "dados-alunos.json"
    try:
        row= loadData(ficheiroDados)
        for user in row:
            if user["email"] == email and user["pass"] == password:
                session["id_user"]= user["numero"]
                session["email"] = email
                session ["nome"] = user["nome"]
                return redirect(url_for("listaFixa"))
            
                
                  
    except Exception:
        logging.exception("Erro ao iniciar sessão")
        return render_template("LoginPage.html", erro="Email ou palavra-passe inválidas"), 500

@app.route("/ListaFixaAlunos")
def listaFixa():
    return render_template("ListaFixaAlunosT.html")

# routa para criar utilizador armazenando no ficheiro .json
@app.route("/CriaAlunoFile", methods=["POST"])
def CriaAlunoFile():
    logging.debug( f"Route /CriaAluno called..." )

    dados = {
        "numero": request.form.get("numero", ""),
        "nif": request.form.get("nif", ""),
        "nome": request.form.get("nome", ""),
        "sobrenome": request.form.get("sobrenome", ""),
        "telefone": request.form.get("telefone", ""),
        "email": request.form.get("email", ""),
        "origem": request.form.get("origem", "")
    }
    foto = request.files.get("foto")
    erros = validarAluno(dados, foto)

    if erros:
        return render_template(
            "FormCriaAlunoT.html", regexes=REGEXES, dados=dados, erros=erros
        ), 400

    extensao = Path(foto.filename).suffix if foto and foto.filename else ""
    nomeFoto = f"{dados['numero']}{extensao}" if extensao else None
    caminhoFoto = PROFILE_DIR / nomeFoto if nomeFoto else None
    cod=f"{secrets.randbelow(1_000_000):06d}"
    aluno = {
        "numero": int(dados["numero"]),
        "nif": dados["nif"],
        "nome": dados["nome"],
        "sobrenome": dados["sobrenome"],
        "telefone": dados["telefone"],
        "email": dados["email"],
        "foto_perfil": nomeFoto,
        "confirmado":"0",
        "cod":cod
    }

    if caminhoFoto and caminhoFoto.exists():
        erros.append("Já existe uma fotografia com esse número de aluno.")
        return render_template(
            "FormCriaAlunoT.html", regexes=REGEXES, dados=dados, erros=erros
        ), 400

    try:
        if caminhoFoto:
            PROFILE_DIR.mkdir(parents=True, exist_ok=True)
            foto.save(caminhoFoto)
        guardarAlunoFicheiro(aluno)
        return redirect (url_for("enviarEmailAutFile",email=aluno["email"]))
    except Exception as erro:
        if caminhoFoto and caminhoFoto.exists():
            caminhoFoto.unlink()
        logging.exception("Failed to create student")
        erros.append("Não foi possível guardar o aluno. Verifica se o número e o NIF já existem e se a fonte de dados está disponível.")
        return render_template(
            "FormCriaAlunoT.html", regexes=REGEXES, dados=dados, erros=erros
        ), 400
    
@app.route('/2verificationFile', methods=["GET"])
def enviarEmailAutFile():
    email = request.args.get("email")
    try:
        
        row = loadData(ficheiroDados) or []

        for user in row:
            if user.get("email") == email and str(user.get("confirmado")) == "0":
                link = url_for("validarAlunoEmailFile", token=user["cod"], _external=True)
                msg = Message(
                    subject="Código de verificação",
                    recipients=[email],
                    body=(
                        f"O teu código de verificação é: {link}\n\n"
                        "Este código expira em 2 minutos."
                    )
                )
                mail.send(msg)
                return render_template("AutenticationCode.html")
            else:
                logging.debug("Conta autenticada")

        return render_template("AutenticationCode.html", aviso="Não foi encontrado nenhum registo pendente para este e-mail.")
    except Exception:
        logging.exception("Erro ao enviar email de verificação")
        return render_template("FormCriaAlunoT.html", regexes=REGEXES, dados={}, erros=["Erro ao enviar o e-mail de verificação."]), 500
    

@app.route ('/verificar', methods=['GET'])
def validarAlunoEmailFile():
    token= request.args.get("token")

    ficheiroDados = DATA_DIR / "dados-alunos.json"
    row= loadData(ficheiroDados)
    for user in row:
        if  user["cod"] == token:
            user["confirmado"]=1
            saveData(ficheiroDados,row)
            return redirect(url_for("loginPage"))
        

#login utlizando a base de dados oracle
@app.route('/logindataoracle', methods=['POST'])
def login():
    if request.method == 'POST':
        email= request.form.get("email")
        password = request.form.get("password")
        row = None
    try:
        with connectMySQL() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                "SELECT numero, palavrapasse FROM alunos_app.alunos WHERE LOWER(email) = LOWER(:email)",
                {"email": (email or "").strip()},
            )
            row = cursor.fetchone()
    except Exception:
        logging.exception("Erro ao iniciar sessão")
        return render_template("LoginPage.html", erro="Erro ao ligar à base de dados."), 500

    if row is None or row[1] != password:
        return render_template("LoginPage.html", erro="E-mail ou palavra-chave incorretos."), 401

    session["id_user"]= row[0]
    session["email"]= email
    return redirect(url_for("ListaAlunos",mode="interativa"))

@app.route ('/verificar', methods=['GET'])
def validarAlunoEmail():
    token= request.args.get["token"]

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT confirmado, cod FROM aluno where cod =:token", {"token":token})

            resul=cursor.fetchone()

    if resul is None:
        logging.debug("Erro ao confirmar o registo")
        return redirect("FormCriaAlunoT.html")

    else:
        cursor.execute("UPDATE aluno SET confirmado=1 WHERE cod=:token", {"cod":token})
        connection.commit()

    return redirect(url_for("loginPage"))




@app.route ('/2verification', methods=["GET"])
def enviarEmailAut():
    email= request.args.get("email")

    with connectOracle() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT cod FROM aluno WHERE email= :email",{"email":email})
            resul= cursor.fetchone()

    
    if resul is None:
        logging.debug("Erro ao encontrar o aluno")
        return render_template("FormCriaAlunoT.html")
    else:
        cod = resul[0]
    link = url_for("validarAluno", token=cod)
    msg = Message(
        subject="Código de verificação",
        recipients=email,
        body=(
            f"O teu código de verificação é: {link}\n\n"
            "Este código expira em 2 minutos."
        ))
    mail.send(msg)
    return render_template("AutenticationCode.html")



        
    



@app.route('/logout') #No fundo o logout não tem uma pagina propria
def logoutdata():
    session.clear()
    return redirect(url_for("static"))


@app.route('/favicon.ico')
def getFavicon():
    logging.debug( f"Route /favicon.ico called..." )
    return send_file( "./static/images/favicon.ico", as_attachment=True, max_age=1 )

@app.route("/ListaAlunos", methods=["GET"])
def ListaAlunos():
    logging.debug( f"Route /ListaAlunos called..." )

    mode = request.args.get( "mode", "fixa" )
    match mode:
        case "interativa":
            templateName = "ListaInterativaAlunosT.html";
            alunos = []
        case "fixa":
            templateName = "ListaFixaAlunosT.html";
            source = request.args.get( "source", "file" )
            alunos = getListaAlunos(source)
        case _:
            templateName = "ListaFixaAlunosT.html";
            source = request.args.get( "source", "file" )
            alunos = getListaAlunos(source)

    return render_template( 
        templateName, 
        curso="Um grande curso", 
        uc="PgWeb - LEIC",
        alinha="right",
        alunos=alunos  )

@app.route("/ListaAlunosRaw", methods=["GET"])
def ListaAlunosRaw():
    logging.debug( f"Route /ListaAlunosRaw called..." )

    source = request.args.get( "source", "file" )
    alunos = getListaAlunos(source)
    return jsonify(alunos)

@app.route("/MostraAluno", methods=["GET", "POST"])
def MostraAluno():
    logging.debug( f"Route /MostraAluno called..." )

    numero = None

    if request.method == "POST":
        numero = request.form.get( "numero", "-1" )

    if request.method == "GET":
        numero = request.args.get( "numero", "-1" )

    source = request.args.get("source", "file")
    alunos = getListaAlunos(source)

    aluno = None
    for aluno in alunos:
        logging.debug( f"Checking {aluno[ 'numero' ]} against {numero}..." )
        if ( int( aluno[ 'numero' ]) == int(numero) ):
            break

    return render_template(
        "ListaFixaAlunosT.html", 
        numero = aluno[ 'numero' ],
        nif = aluno[ 'nif' ],
        nome = aluno[ 'nome' ], 
        sobrenome = aluno[ 'sobrenome' ],
        email = aluno[ 'email' ],
        telefone= aluno[ 'telefone' ],
        foto = aluno[ 'foto_perfil' ]  )

@app.route("/FormCriaAluno", methods=["GET"])
def FormCriaAluno():
    return render_template(
        "FormCriaAlunoT.html",
        regexes=REGEXES,
        dados={},
        erros=[]
    )

@app.route("/CriaAluno", methods=["POST"])
def CriaAluno():
    logging.debug( f"Route /CriaAluno called..." )

    dados = {
        "numero": request.form.get("numero", ""),
        "nif": request.form.get("nif", ""),
        "nome": request.form.get("nome", ""),
        "sobrenome": request.form.get("sobrenome", ""),
        "telefone": request.form.get("telefone", ""),
        "email": request.form.get("email", ""),
        "origem": request.form.get("origem", "")
    }
    foto = request.files.get("foto")
    erros = validarAluno(dados, foto)

    if erros:
        return render_template(
            "FormCriaAlunoT.html", regexes=REGEXES, dados=dados, erros=erros
        ), 400

    extensao = Path(foto.filename).suffix if foto and foto.filename else ""
    nomeFoto = f"{dados['numero']}{extensao}" if extensao else None
    caminhoFoto = PROFILE_DIR / nomeFoto if nomeFoto else None
    cod=f"secrets.randbelow(1_000_000):06d"
    aluno = {
        "numero": int(dados["numero"]),
        "nif": dados["nif"],
        "nome": dados["nome"],
        "sobrenome": dados["sobrenome"],
        "telefone": dados["telefone"],
        "email": dados["email"],
        "foto_perfil": nomeFoto,
        "confirmado":"0",
        "cod":cod
    }

    if caminhoFoto and caminhoFoto.exists():
        erros.append("Já existe uma fotografia com esse número de aluno.")
        return render_template(
            "FormCriaAlunoT.html", regexes=REGEXES, dados=dados, erros=erros
        ), 400

    try:
        if caminhoFoto:
            PROFILE_DIR.mkdir(parents=True, exist_ok=True)
            foto.save(caminhoFoto)

        guardarAlunoBaseDados("Oracle", aluno)
        return redirect (url_for("enviarEmailAut",email=aluno["email"]))
    except Exception as erro:
        if caminhoFoto and caminhoFoto.exists():
            caminhoFoto.unlink()
        logging.exception("Failed to create student")
        erros.append("Não foi possível guardar o aluno. Verifica se o número e o NIF já existem e se a fonte de dados está disponível.")
        return render_template(
            "FormCriaAlunoT.html", regexes=REGEXES, dados=dados, erros=erros
        ), 400
    

   # return render_template(
        #"CartaoAlunoT.html",
       # numero=aluno["numero"],
       # nif=aluno["nif"],
       # nome=aluno["nome"],
       # sobrenome=aluno["sobrenome"],
       # email=aluno["email"],
       # telefone=aluno["telefone"],
       # foto=aluno["foto_perfil"]
   # )
