"""Execute flask --app app_flask run --port 8000 nesta pasta."""

from flask import Flask, jsonify, redirect, request
from suapy import SuapAuthError, SuapError
from oauth_demo import concluir, iniciar

app = Flask(__name__)


@app.get("/entrar")
def entrar():
    url, chave, seguro = iniciar()
    resposta = redirect(url)
    resposta.set_cookie("tentativa", chave, httponly=True, secure=seguro,
                        samesite="Lax", max_age=600)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@app.get("/retorno")
def retorno():
    try:
        resposta = jsonify(concluir(request.cookies.get("tentativa"), request.args))
    except SuapAuthError:
        resposta = jsonify(erro="Autorização inválida ou cancelada.")
        resposta.status_code = 403
    except SuapError:
        resposta = jsonify(erro="Falha ao consultar o SUAP.")
        resposta.status_code = 502
    resposta.delete_cookie("tentativa")
    resposta.headers["Cache-Control"] = "no-store"
    return resposta
