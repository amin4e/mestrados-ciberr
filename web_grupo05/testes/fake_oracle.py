# Imita o Oracle com SQLite, só para os testes (não é usado pela aplicação).
# Traduz as poucas coisas do Oracle que o Server.py usa.
import datetime
import re
import sqlite3
import sys
import types

DB = None   # caminho do ficheiro SQLite (definido pelo teste)


def traduz(sql):
    s = sql.replace("NVL(", "IFNULL(")
    s = re.sub(r"SYSTIMESTAMP \+ INTERVAL '(\d+)' MINUTE", r"datetime('now','localtime','+\1 minutes')", s)
    s = s.replace("SYSTIMESTAMP", "datetime('now','localtime')").replace("SYSDATE", "datetime('now','localtime')")
    s = re.sub(r"TO_DATE\((:\w+), 'YYYY-MM-DD'\)", r"\1", s)
    s = re.sub(r"LISTAGG\(([^,]+), '([^']*)'\) WITHIN GROUP \(ORDER BY [^)]+\)", r"group_concat(\1, '\2')", s)
    return s


ISO = re.compile(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2}:\d{2}(\.\d+)?)?$")


def converte(v):
    if isinstance(v, str) and ISO.match(v):
        return datetime.datetime.fromisoformat(v)
    return v


class Cursor:
    def __init__(self, c):
        self.c = c

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def execute(self, sql, params=None):
        self.c.execute(traduz(sql), params or {})

    @property
    def description(self):
        return self.c.description

    @property
    def rowcount(self):
        return self.c.rowcount

    def fetchone(self):
        r = self.c.fetchone()
        return None if r is None else tuple(converte(v) for v in r)

    def fetchall(self):
        return [tuple(converte(v) for v in r) for r in self.c.fetchall()]


class Ligacao:
    def __init__(self):
        self.con = sqlite3.connect(DB)
        self.con.execute("PRAGMA foreign_keys = ON")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.con.close()          # sem commit = rollback, como no Oracle

    def cursor(self):
        return Cursor(self.con.cursor())

    def commit(self):
        self.con.commit()


def connectOracle():
    return Ligacao()


def criar_bd(script):
    """Cria a BD SQLite a partir do script Oracle do projeto."""
    sql = open(script, encoding="utf-8").read()
    sql = sql.replace("alunos_app.", "")
    sql = re.sub(r"ALTER SESSION[^;]*;", "", sql)
    sql = re.sub(r"TIMESTAMP '([^']+)'", r"'\1'", sql)
    sql = re.sub(r"DATE '([^']+)'", r"'\1'", sql)
    sql = re.sub(r"--.*", "", sql).replace("COMMIT;", "")

    # o SQLite exige os FOREIGN KEY depois das colunas (o Oracle aceita no meio)
    def reordena(m):
        corpo = m.group(2)
        fks = re.findall(r"^\s*FOREIGN KEY[^\n]*?(?=,?\s*$)", corpo, flags=re.M)
        if not fks:
            return m.group(0)
        corpo = re.sub(r"^\s*FOREIGN KEY[^\n]*\n", "", corpo + "\n", flags=re.M).rstrip().rstrip(",")
        return m.group(1) + corpo + ",\n" + ",\n".join(f.strip().rstrip(",") for f in fks) + "\n);"
    sql = re.sub(r"(CREATE TABLE [^(]+\(\n)(.*?)\n\s*\);", reordena, sql, flags=re.S)

    con = sqlite3.connect(DB)
    con.executescript(sql)
    con.commit()
    con.close()


# substitui o módulo src.Utils_DB pelo falso (o Server.py importa daqui)
modulo = types.ModuleType("src.Utils_DB")
modulo.connectOracle = connectOracle
modulo.connectMySQL = None
modulo.connectPostgreSQL = None
sys.modules["src.Utils_DB"] = modulo
