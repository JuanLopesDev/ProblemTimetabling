"""AutenticaÃ§Ã£o por sessÃ£o Django e permissÃµes compartilhadas pelas duas APIs."""

from django.core.exceptions import ObjectDoesNotExist, ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.response import Response

from .models import Usuario

SESSION_KEY = "orbe_usuario_id"


class AcademicSessionAuthentication(BaseAuthentication):
    def authenticate(self, request):
        usuario = Usuario.objects.filter(pk=request.session.get(SESSION_KEY), ativo=True).first()
        if usuario is None:
            return None
        SessionAuthentication().enforce_csrf(request)
        return usuario, None


class AcademicPermission(BasePermission):
    """CoordenaÃ§Ã£o mantÃ©m cadastros; administraÃ§Ã£o mantÃ©m usuÃ¡rios; docente consulta."""
    def has_permission(self, request, view):
        user = request.user
        if not getattr(user, "is_authenticated", False):
            return False
        model = getattr(getattr(view, "queryset", None), "model", None)
        if user.papel == "ADMIN":
            return True
        if model is Usuario:
            return False
        if user.papel == "COORDENADOR":
            return True
        # Docente usa o adaptador UI para consultar sua grade e gravar disponibilidade.
        return request.method in SAFE_METHODS and model is not None and model.__name__ in {
            "Slot", "PeriodoAula", "Disciplina", "Curso", "Turma", "PeriodoLetivo"
        }


def require_role(request, *roles):
    if not getattr(request.user, "is_authenticated", False) or request.user.papel not in roles:
        raise PermissionDenied("Seu perfil nÃ£o permite esta operaÃ§Ã£o.")


def api_exception_handler(exc, context):
    from rest_framework.views import exception_handler
    if isinstance(exc, ProtectedError):
        return Response({"detail": "Registro em uso. O histÃ³rico de horÃ¡rios foi preservado."}, status=409)
    if isinstance(exc, DjangoValidationError):
        return Response({"detail": " ".join(exc.messages)}, status=400)
    if isinstance(exc, IntegrityError):
        return Response({"detail": "Dados duplicados ou referÃªncias invÃ¡lidas."}, status=409)
    if isinstance(exc, ObjectDoesNotExist):
        return Response({"detail": "Registro nÃ£o encontrado."}, status=404)
    return exception_handler(exc, context)
