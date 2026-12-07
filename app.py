"""Setor Lambda: blog pessoal sobre o universo Half-Life (Flask + SQLite)."""
import hmac
import os
import secrets
import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from markupsafe import Markup, escape

from seed import ARTIGOS_INICIAIS

BASE_DIR = Path(__file__).resolve().parent
CATEGORIAS = ["Artigos", "Tutoriais", "Notícias", "Dicas"]
LIMITES = {"titulo": 120, "resumo": 240, "autor": 60, "conteudo": 20000}

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", "lambda"),
    DATABASE=os.environ.get("DATABASE", str(BASE_DIR / "blog.db")),
    SESSION_COOKIE_SAMESITE="Lax",
)


# ---------- Banco de dados ----------

def get_db():
    """Abre uma conexão por requisição."""
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Cria a tabela e insere os artigos iniciais se o banco estiver vazio."""
    db = get_db()
    db.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
    if db.execute("SELECT COUNT(*) FROM artigos").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO artigos (titulo, categoria, autor, resumo, conteudo, criado_em) "
            "VALUES (:titulo, :categoria, :autor, :resumo, :conteudo, :criado_em)",
            ARTIGOS_INICIAIS,
        )
    db.commit()


# ---------- Segurança e formatação ----------

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def verificar_csrf():
    if request.method == "POST":
        enviado = request.form.get("csrf", "")
        esperado = session.get("csrf", "")
        if not esperado or not hmac.compare_digest(enviado.encode(), esperado.encode()):
            abort(400)


def login_obrigatorio(view):
    @wraps(view)
    def protegida(*args, **kwargs):
        if not session.get("admin"):
            flash("Acesso restrito. Identifique-se para continuar.", "erro")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return protegida


@app.template_filter("data_br")
def data_br(valor):
    return datetime.fromisoformat(valor).strftime("%d/%m/%Y")


@app.template_filter("formatar")
def formatar(texto):
    """Converte o texto do artigo em HTML seguro.

    Linhas em branco separam blocos; "## " vira subtítulo e "- " vira lista.
    Todo o conteúdo é escapado antes de ir para a página.
    """
    html = []
    for bloco in texto.replace("\r\n", "\n").split("\n\n"):
        linhas = [l.strip() for l in bloco.split("\n") if l.strip()]
        if not linhas:
            continue
        if linhas[0].startswith("## "):
            html.append(f"<h2>{escape(linhas.pop(0)[3:])}</h2>")
        if not linhas:
            continue
        if all(l.startswith("- ") for l in linhas):
            itens = "".join(f"<li>{escape(l[2:])}</li>" for l in linhas)
            html.append(f"<ul>{itens}</ul>")
        else:
            html.append("<p>" + "<br>".join(str(escape(l)) for l in linhas) + "</p>")
    return Markup("\n".join(html))


@app.context_processor
def contexto_global():
    return {"categorias": CATEGORIAS, "csrf_token": csrf_token}


# ---------- Rotas ----------

@app.route("/")
def index():
    categoria = request.args.get("categoria", "")
    busca = request.args.get("q", "").strip()
    sql, filtros, valores = "SELECT * FROM artigos", [], []
    if categoria in CATEGORIAS:
        filtros.append("categoria = ?")
        valores.append(categoria)
    else:
        categoria = ""
    if busca:
        filtros.append("(titulo LIKE ? OR resumo LIKE ? OR conteudo LIKE ?)")
        valores += [f"%{busca}%"] * 3
    if filtros:
        sql += " WHERE " + " AND ".join(filtros)
    sql += " ORDER BY criado_em DESC, id DESC"
    artigos = get_db().execute(sql, valores).fetchall()
    return render_template("index.html", artigos=artigos,
                           categoria=categoria, busca=busca)


@app.route("/artigo/<int:artigo_id>")
def artigo(artigo_id):
    linha = get_db().execute(
        "SELECT * FROM artigos WHERE id = ?", (artigo_id,)).fetchone()
    if linha is None:
        abort(404)
    return render_template("artigo.html", artigo=linha)


@app.route("/publicar", methods=["GET", "POST"])
@login_obrigatorio
def publicar():
    dados = {campo: "" for campo in (*LIMITES, "categoria")}
    erros = []
    if request.method == "POST":
        dados = {c: request.form.get(c, "").strip() for c in dados}
        for campo, limite in LIMITES.items():
            nome = {"titulo": "título", "conteudo": "conteúdo"}.get(campo, campo)
            if not dados[campo]:
                erros.append(f"Preencha o campo {nome}.")
            elif len(dados[campo].replace("\r\n", "\n")) > limite:
                erros.append(f"O campo {nome} passa de {limite} caracteres.")
        if dados["categoria"] not in CATEGORIAS:
            erros.append("Escolha uma categoria.")
        if not erros:
            db = get_db()
            cursor = db.execute(
                "INSERT INTO artigos (titulo, categoria, autor, resumo, conteudo, criado_em) "
                "VALUES (:titulo, :categoria, :autor, :resumo, :conteudo, :criado_em)",
                {**dados, "criado_em": datetime.now().isoformat(timespec="seconds")},
            )
            db.commit()
            flash("Transmissão enviada: artigo publicado.", "ok")
            return redirect(url_for("artigo", artigo_id=cursor.lastrowid))
    return render_template("publicar.html", dados=dados, erros=erros,
                           limites=LIMITES)


@app.route("/artigo/<int:artigo_id>/excluir", methods=["POST"])
@login_obrigatorio
def excluir(artigo_id):
    db = get_db()
    db.execute("DELETE FROM artigos WHERE id = ?", (artigo_id,))
    db.commit()
    flash("Artigo excluído.", "ok")
    return redirect(url_for("index"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        senha = request.form.get("senha", "")
        if hmac.compare_digest(senha.encode(), app.config["ADMIN_PASSWORD"].encode()):
            session.clear()
            session["admin"] = True
            return redirect(url_for("publicar"))
        flash("Senha incorreta.", "erro")
    return render_template("login.html")


@app.route("/sair", methods=["POST"])
def sair():
    session.clear()
    return redirect(url_for("index"))


@app.errorhandler(404)
def nao_encontrado(_error):
    return render_template("404.html"), 404


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
