import os
import re
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, g
from flask_cors import CORS

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'historico.db')

app = Flask(__name__)
CORS(app)

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS anuncios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                descricao TEXT NOT NULL,
                keywords TEXT NOT NULL,
                preco_venda REAL,
                custo REAL,
                comissao REAL,
                frete REAL,
                lucro_liquido REAL,
                criado_em TEXT
            )
            """
        )
def sugerir_keywords(titulo, extras=None):
    stopwords = {"de", "da", "do", "das", "dos", "e", "para", "com", "em",
                 "um", "uma", "o", "a", "os", "as", "na", "no", "por"}
    palavras = re.findall(r"[\wÀ-ú]+", titulo.lower())
    keywords = [p for p in palavras if p not in stopwords and len(p) > 2]

    sinonimos = {
        "camiseta": ["camisa", "t-shirt", "regata", "blusa"],
        "tenis": ["tênis", "sneaker", "calçado", "corrida"],
        "calca": ["calça", "jeans", "bermuda", "pants"],
        "celular": ["smartphone", "telefone", "aparelho", "mobile"],
        "bone": ["boné", "chapéu", "touch", "cap"],
    }
    for palavra in palavras:
        for chave, lista in sinonimos.items():
            if palavra == chave:
                keywords.extend(lista)

    if extras:
        keywords.extend([e.strip().lower() for e in extras if e.strip()])

    vistos = set()
    resultado = []
    for k in keywords:
        if k not in vistos:
            vistos.add(k)
            resultado.append(k)
    return resultado

def gerar_titulos(dados):
    partes = [p for p in [
        dados.get("nome"),
        dados.get("marca"),
        dados.get("modelo"),
        dados.get("cor"),
        dados.get("tamanho"),
        f"{dados.get('quantidade')} Un" if dados.get("quantidade") else None,
    ] if p]

    base = " ".join(partes)
    variantes = set()
    variantes.add(base)

    condicao = dados.get("condicao")
    if condicao:
        variantes.add(f"{base} {condicao}")
        variantes.add(f"{base} - {condicao}")

    variantes.add(f"{base} Original")
    variantes.add(f"{base} - Produto Original")

    marcado = f"{dados.get('marca', '').upper()}" if dados.get("marca") else ""
    if marcado and marcado not in base.upper():
        variantes.add(f"{marcado} {base}")

    kw = dados.get("keyword")
    if kw:
        variantes.add(f"{base} - {kw}")

    lista = list(variantes)
    lista.sort(key=len)
    return lista[:5]

def gerar_descricao(dados):
    titulo = dados.get("titulo") or "Produto"
    marca = dados.get("marca")
    caracteristicas = dados.get("caracteristicas") or []
    itens = "".join(f"<li>{c}</li>" for c in caracteristicas)
    if not itens:
        itens = "<li>Produto novo e original</li><li>Alta qualidade</li>"

    descricao = f"""
    <h2>{titulo}</h2>
    <p><strong>Marca:</strong> {marca or 'Original'}</p>
    <p>Compre com segurança! Produto {dados.get('condicao', 'novo')}, pronto para envio.</p>
    <h3>Características:</h3>
    <ul>{itens}</ul>
    <h3>Garantia:</h3>
    <p>{dados.get('garantia', 'Garantia do fabricante')}</p>
    <p>Envio rápido e seguro para todo o Brasil.</p>
    """
    return " ".join(descricao.split())

def calcular_preco(custo, comissao, taxa_fixa, frete, margem):
    comissao /= 100
    margem /= 100
    denominador = 1 - comissao - margem
    if denominador <= 0:
        raise ValueError("Comissão + margem não pode chegar a 100%.")
    preco = (custo + taxa_fixa + frete) / denominador
    lucro = preco - (preco * comissao) - taxa_fixa - frete - custo
    return round(preco, 2), round(lucro, 2)



@app.post("/api/gerar-titulo")
def api_gerar_titulo():
    return jsonify({"titulos": gerar_titulos(request.get_json(force=True))})

@app.post("/api/keywords")
def api_keywords():
    dados = request.get_json(force=True)
    return jsonify({"keywords": sugerir_keywords(dados.get("titulo", ""), dados.get("extras"))})


@app.post("/api/descricao")
def api_descricao():
    return jsonify({"descricao": gerar_descricao(request.get_json(force=True))})


@app.post("/api/preco")
def api_preco():
    dados = request.get_json(force=True)
    try:
        preco, lucro = calcular_preco(
            custo=float(dados.get("custo", 0)),
            comissao=float(dados.get("comissao", 13)),
            taxa_fixa=float(dados.get("taxa_fixa", 5)),
            frete=float(dados.get("frete", 0)),
            margem=float(dados.get("margem", 30)),
        )
        return jsonify({"preco_venda": preco, "lucro_liquido": lucro})
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400

@app.post("/api/anuncio")
def api_salvar_anuncio():
    dados = request.get_json(force=True)
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO anuncios (titulo, descricao, keywords, preco_venda, custo,
                              comissao, frete, lucro_liquido, criado_em)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            dados.get("titulo", ""),
            dados.get("descricao", ""),
            ", ".join(dados.get("keywords", [])),
            dados.get("preco_venda"),
            dados.get("custo"),
            dados.get("comissao"),
            dados.get("frete"),
            dados.get("lucro_liquido"),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid}), 201

@app.get("/api/anuncios")
def api_listar_anuncios():
    rows = get_db().execute(
        "SELECT * FROM anuncios ORDER BY id DESC"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/api/anuncios/<int:anuncio_id>")
def api_buscar_anuncio(anuncio_id):
    row = get_db().execute(
        "SELECT * FROM anuncios WHERE id = ?", (anuncio_id,)
    ).fetchone()
    if row is None:
        return jsonify({"erro": "Anúncio não encontrado."}), 404
    return jsonify(dict(row))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)