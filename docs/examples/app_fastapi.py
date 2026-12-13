"""Execute uvicorn app_fastapi:app --port 8000 nesta pasta."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from suapy import SuapAuthError, SuapError
from oauth_demo import concluir, iniciar

app = FastAPI()


@app.get("/entrar")
def entrar():
    url, chave, seguro = iniciar()
    resposta = RedirectResponse(url, status_code=302)
    resposta.set_cookie("tentativa", chave, httponly=True, secure=seguro,
                        samesite="lax", max_age=600)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@app.get("/retorno")
def retorno(request: Request):
    try:
        resposta = JSONResponse(concluir(request.cookies.get("tentativa"), request.query_params))
    except SuapAuthError:
        resposta = JSONResponse({"erro": "Autorização inválida ou cancelada."}, status_code=403)
    except SuapError:
        resposta = JSONResponse({"erro": "Falha ao consultar o SUAP."}, status_code=502)
    resposta.delete_cookie("tentativa")
    resposta.headers["Cache-Control"] = "no-store"
    return resposta
