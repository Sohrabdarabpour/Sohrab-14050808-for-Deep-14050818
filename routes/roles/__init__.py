from flask import Blueprint

roles_bp = Blueprint("roles", __name__, url_prefix="/roles")

from . import role_routes  # noqa: E402, F401

__all__ = ["roles_bp"]
