"""Preparação local de uma tentativa OAuth 2.0."""

import base64
import hashlib
import secrets


def gerar_pkce() -> tuple[str, str]:
    """Retorna (verifier, challenge S256). Guarde o verifier na sessão do servidor."""
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return verifier, base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
