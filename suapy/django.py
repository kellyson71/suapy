"""Inclua suapy.django nas URLs e configure SUAP_OAUTH e SUAP_USER_RESOLVER."""

from django.conf import settings
from django.contrib.auth import login
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import resolve_url
from django.urls import path
from django.utils.module_loading import import_string
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .exceptions import SuapAuthError, SuapError
from .web import OAuthWeb

app_name = "suapy"


def _fluxo():
    if settings.SESSION_ENGINE == "django.contrib.sessions.backends.signed_cookies":
        raise ImproperlyConfigured("OAuth exige sessões armazenadas no servidor.")
    return OAuthWeb(**settings.SUAP_OAUTH)


@never_cache
@require_GET
def entrar(request):
    return HttpResponseRedirect(_fluxo().iniciar(request.session))


@never_cache
@require_GET
def retorno(request):
    try:
        perfil = _fluxo().concluir(request.session, request.GET)
    except SuapAuthError:
        return HttpResponse("Autorização inválida ou cancelada.", status=403)
    except SuapError:
        return HttpResponse("Falha ao consultar o SUAP.", status=502)
    resolver = import_string(settings.SUAP_USER_RESOLVER)
    usuario = resolver(request, perfil)
    if usuario is None or not usuario.is_active:
        return HttpResponse("Conta sem acesso.", status=403)
    login(request, usuario, backend=getattr(settings, "SUAP_AUTH_BACKEND", None))
    return HttpResponseRedirect(resolve_url(settings.LOGIN_REDIRECT_URL))


urlpatterns = [
    path("entrar/", entrar, name="entrar"),
    path("retorno/", retorno, name="retorno"),
]
