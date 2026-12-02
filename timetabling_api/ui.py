"""Adaptador REST entre o banco relacional e o formato de registros usado pelas telas React.

As telas trabalham com linhas planas (Row) e identificadores de texto; este módulo traduz essas
linhas para os modelos do banco e devolve o estado completo já no formato que a interface consome.
"""

from datetime import time

from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.middleware.csrf import get_token
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from .access import SESSION_KEY, require_role
from django.db import IntegrityError, transaction
from django.db.models import Max, ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Alocacao,
    AulaAgendada,
    Curso,
    CursoDisciplina,
    Disciplina,
    Disponibilidade,
    ExecucaoGeracao,
    NivelEnsino,
    PapelUsuario,
    PeriodoAula,
    PeriodoLetivo,
    PreferenciaDisciplina,
    Professor,
    ProfessorDisciplina,
    Slot,
    Turma,
    Turno,
    Usuario,
)
from .serializers import ExecucaoGeracaoSerializer
from .services import _obter_periodo_letivo_padrao

DIA_UI = dict(Slot._meta.get_field("dia_semana").choices)  # "SEG" -> "Segunda-feira"
DIA_DB = {v: k for k, v in DIA_UI.items()}
TURNO_UI = {Turno.MANHA: "Manhã", Turno.TARDE: "Tarde", Turno.NOITE: "Noite"}
TURNO_DB = {v: k for k, v in TURNO_UI.items()}


class ErroDominio(Exception):
    """Erro com mensagem pronta para ser exibida à equipe escolar."""


# ---------- Leitura: banco -> formato da interface ----------

def nome_de_email(email: str) -> str:
    """Gera um nome legível a partir do e-mail (o modelo não guarda nome)."""
    return email.split("@")[0].replace(".", " ").replace("_", " ").title()


def conta_ui(u: Usuario) -> dict:
    return {"id": str(u.id), "name": u.nome or nome_de_email(u.email), "email": u.email, "role": u.papel}


def periodo_ativo() -> PeriodoLetivo:
    return PeriodoLetivo.objects.filter(ativo=True).order_by("-id").first() or _obter_periodo_letivo_padrao()


def estado_completo(usuario=None) -> dict:
    """Monta todas as coleções consumidas pelas telas a partir do banco."""
    periodo = periodo_ativo()

    slots = [
        {
            "id": str(s.id),
            "dia": DIA_UI[s.dia_semana],
            "turno": TURNO_UI[s.periodo_aula.turno],
            "inicio": s.periodo_aula.hora_inicio.strftime("%H:%M"),
            "duracao": str(s.periodo_aula.duracao_min),
        }
        for s in Slot.objects.select_related("periodo_aula").order_by(
            "periodo_aula__turno", "periodo_aula__hora_inicio", "id"
        )
    ]

    academic = [
        {"id": f"curso-{c.id}", "tipo": "Curso", "nome": c.nome, "detalhes": c.get_nivel_ensino_display()}
        for c in Curso.objects.order_by("id")
    ]
    for t in Turma.objects.select_related("curso").filter(periodo_letivo=periodo).order_by("id"):
        academic.append(
            {
                "id": f"turma-{t.id}",
                "tipo": "Turma",
                "nome": f"{t.serie} {t.identificador}".strip(),
                "turno": TURNO_UI[t.turno],
                "curso": t.curso.nome,
                "qtd_alunos": str(t.qtd_alunos),
                "detalhes": f"{t.curso.nome} · {t.qtd_alunos} alunos",
            }
        )
    academic += [
        {"id": f"disc-{d.id}", "tipo": "Disciplina", "nome": d.nome, "detalhes": "Disciplina curricular"}
        for d in Disciplina.objects.order_by("nome")
    ]

    allocations = [
        {
            "id": str(a.id),
            "materia": f"disc-{a.disciplina_id}",
            "professor": a.professor.usuario.email,
            "turma": f"turma-{a.turma_id}",
            "aulas": str(a.aulas_semana),
        }
        for a in Alocacao.objects.select_related("professor__usuario").filter(turma__periodo_letivo=periodo)
    ]

    availability = [
        {"id": str(d.id), "email": d.professor.usuario.email, "slotId": str(d.slot_id)}
        for d in Disponibilidade.objects.select_related("professor__usuario").filter(periodo_letivo=periodo)
    ]

    ultima = ExecucaoGeracao.objects.filter(periodo_letivo=periodo).order_by("-id").first()

    estado = {
        "setup_required": not Usuario.objects.filter(papel=PapelUsuario.ADMIN).exists(),
        "current_user": conta_ui(usuario) if usuario else None,
        "periodo_letivo": {"id": periodo.id, "rotulo": periodo.rotulo},
        "accounts": [conta_ui(u) for u in Usuario.objects.filter(ativo=True).order_by("id")],
        "slots": slots,
        "academic": academic,
        "allocations": allocations,
        "availability": availability,
        "ultima_execucao": ExecucaoGeracaoSerializer(ultima).data if ultima else None,
    }

    if usuario and usuario.papel == PapelUsuario.PROFESSOR:
        estado["accounts"] = [conta_ui(usuario)]
        estado["availability"] = [a for a in availability if a["email"].lower() == usuario.email.lower()]
        estado["allocations"] = [a for a in allocations if a["professor"].lower() == usuario.email.lower()]
        ultima_ui = estado["ultima_execucao"]
        if ultima_ui:
            # Métricas gerais não são recalculadas: deixam de ser expostas ao docente.
            ultima_ui["grade"] = [g for g in ultima_ui["grade"] if str(g["professorEmail"]).lower() == usuario.email.lower()]
            ultima_ui["aulas_agendadas"] = [a for a in ultima_ui["aulas_agendadas"] if a["professor"] == usuario.professor.pk]
            ultima_ui["parametros"] = None
            ultima_ui["metricas"] = None
            ultima_ui["diagnosticos"] = []
    return estado


# ---------- Escrita: formato da interface -> banco ----------

def _id_numerico(valor: str, prefixo: str = "") -> int:
    texto = str(valor or "")
    if prefixo and texto.startswith(prefixo):
        texto = texto[len(prefixo):]
    if not texto.isdigit():
        raise ErroDominio("Registro não encontrado. Atualize a página e tente novamente.")
    return int(texto)


def _professor_por_email(email: str) -> Professor:
    prof = Professor.objects.select_related("usuario").filter(usuario__email__iexact=email).first()
    if prof is None:
        raise ErroDominio("Professor não encontrado.")
    return prof


def _hora(valor: str) -> time:
    try:
        h, m = (int(x) for x in str(valor).split(":")[:2])
        return time(h, m)
    except (ValueError, TypeError):
        raise ErroDominio("Confira o horário informado.")


def salvar_slot(row: dict, slot_id: int | None) -> None:
    turno = TURNO_DB.get(row.get("turno"))
    dia = DIA_DB.get(row.get("dia"))
    if not turno or not dia:
        raise ErroDominio("Informe dia e turno válidos.")
    inicio, duracao = _hora(row.get("inicio")), int(row.get("duracao") or 0)

    if duracao <= 0 or inicio.hour * 60 + inicio.minute + duracao > 1440:
        raise ErroDominio("Informe duração positiva e término dentro do mesmo dia.")
    slot = Slot.objects.get(pk=slot_id) if slot_id else Slot()
    antigo = slot.periodo_aula if slot_id else None
    if slot_id and AulaAgendada.objects.filter(slot=slot).exists():
        if (slot.dia_semana, antigo.turno, antigo.hora_inicio, antigo.duracao_min) != (dia, turno, inicio, duracao):
            raise ErroDominio("Este horário integra uma grade gerada. Cadastre um novo horário para preservar o histórico.")
    periodo = PeriodoAula.objects.filter(turno=turno, hora_inicio=inicio).first()
    if periodo is None:
        if antigo and antigo.slots.count() == 1:
            periodo = antigo
            if periodo.turno != turno:
                periodo.ordem = (PeriodoAula.objects.filter(turno=turno).aggregate(m=Max("ordem"))["m"] or 0) + 1
            periodo.turno, periodo.hora_inicio = turno, inicio
        else:
            ordem = (PeriodoAula.objects.filter(turno=turno).aggregate(m=Max("ordem"))["m"] or 0) + 1
            periodo = PeriodoAula(turno=turno, ordem=ordem, hora_inicio=inicio)
    if periodo.pk and periodo.duracao_min != duracao and AulaAgendada.objects.filter(slot__periodo_aula=periodo).exists():
        raise ErroDominio("A duração pertence a uma grade gerada e não pode ser alterada.")
    periodo.duracao_min = duracao
    periodo.full_clean()
    # Também verifica turnos distintos no mesmo dia, como o motor.
    for outro in Slot.objects.select_related("periodo_aula").filter(dia_semana=dia).exclude(pk=slot_id):
        if outro.periodo_aula_id == periodo.pk:
            continue
        pa = outro.periodo_aula
        ini = pa.hora_inicio.hour * 60 + pa.hora_inicio.minute
        novo = inicio.hour * 60 + inicio.minute
        if novo < ini + pa.duracao_min and ini < novo + duracao:
            raise ErroDominio("Esse horário se sobrepõe a outro no mesmo dia.")
    periodo.save()
    slot.periodo_aula, slot.dia_semana = periodo, dia
    slot.full_clean()
    slot.save()
    if antigo and antigo.pk != periodo.pk and not antigo.slots.exists():
        antigo.delete()


def salvar_academico(row: dict, row_id: str | None) -> None:
    tipo, nome = row.get("tipo"), str(row.get("nome") or "").strip()
    if not nome:
        raise ErroDominio("Informe o nome.")

    if tipo == "Curso":
        nivel = NivelEnsino.FUNDAMENTAL if "fundamental" in str(row.get("detalhes", "")).lower() else NivelEnsino.MEDIO
        curso = Curso.objects.get(pk=_id_numerico(row_id, "curso-")) if row_id else Curso()
        curso.nome, curso.nivel_ensino = nome, nivel
        curso.save()
    elif tipo == "Disciplina":
        disc = Disciplina.objects.get(pk=_id_numerico(row_id, "disc-")) if row_id else Disciplina()
        disc.nome = nome
        disc.save()
    elif tipo == "Turma":
        partes = nome.rsplit(" ", 1)
        serie, identificador = (partes[0], partes[1]) if len(partes) == 2 else (nome, "A")
        curso = Curso.objects.filter(nome=row.get("curso")).first() or Curso.objects.order_by("id").first()
        if curso is None:
            curso = Curso.objects.create(nome="Ensino Médio", nivel_ensino=NivelEnsino.MEDIO)
        turma = Turma.objects.get(pk=_id_numerico(row_id, "turma-")) if row_id else Turma(qtd_alunos=30)
        turma.curso, turma.periodo_letivo = curso, periodo_ativo()
        turma.serie, turma.identificador = serie[:20], identificador[:20]
        turma.turno = TURNO_DB.get(row.get("turno"), Turno.MANHA)
        turma.qtd_alunos = int(row.get("qtd_alunos") or turma.qtd_alunos)
        turma.full_clean()
        turma.save()
    else:
        raise ErroDominio("Escolha o tipo de cadastro.")


def salvar_alocacao(row: dict, aloc_id: int | None) -> None:
    aulas = int(row.get("aulas") or 0)
    if aulas <= 0:
        raise ErroDominio("Informe a quantidade de aulas por semana.")
    aloc = Alocacao.objects.get(pk=aloc_id) if aloc_id else Alocacao()
    aloc.turma_id = _id_numerico(row.get("turma"), "turma-")
    aloc.disciplina_id = _id_numerico(row.get("materia"), "disc-")
    aloc.professor = _professor_por_email(row.get("professor"))
    aloc.aulas_semana = aulas
    aloc.save()
    ProfessorDisciplina.objects.get_or_create(professor=aloc.professor, disciplina_id=aloc.disciplina_id)


def salvar_disponibilidade(row: dict, disp_id: int | None) -> None:
    disp = Disponibilidade.objects.get(pk=disp_id) if disp_id else Disponibilidade()
    disp.professor = _professor_por_email(row.get("email"))
    disp.slot_id = _id_numerico(row.get("slotId"))
    disp.periodo_letivo = periodo_ativo()
    disp.save()


SALVAR = {
    "slots": lambda row, rid: salvar_slot(row, _id_numerico(rid) if rid else None),
    "academic": salvar_academico,
    "allocations": lambda row, rid: salvar_alocacao(row, _id_numerico(rid) if rid else None),
    "availability": lambda row, rid: salvar_disponibilidade(row, _id_numerico(rid) if rid else None),
}


def remover(section: str, row_id: str) -> None:
    """Remove um registro e as dependências que pertencem exclusivamente a ele."""
    if section == "slots":
        slot = Slot.objects.get(pk=_id_numerico(row_id))
        if AulaAgendada.objects.filter(slot=slot).exists():
            raise ErroDominio("Este horário integra uma grade gerada e não pode ser removido.")
        Disponibilidade.objects.filter(slot=slot).delete()
        periodo = slot.periodo_aula
        slot.delete()
        if not periodo.slots.exists():
            periodo.delete()
    elif section == "allocations":
        aloc = Alocacao.objects.get(pk=_id_numerico(row_id))
        if AulaAgendada.objects.filter(alocacao=aloc).exists():
            raise ErroDominio("Esta alocação integra uma grade gerada e não pode ser removida.")
        aloc.delete()
    elif section == "availability":
        Disponibilidade.objects.filter(pk=_id_numerico(row_id)).delete()
    elif section == "academic":
        if row_id.startswith("curso-"):
            Curso.objects.get(pk=_id_numerico(row_id, "curso-")).delete()
        elif row_id.startswith("turma-"):
            Turma.objects.get(pk=_id_numerico(row_id, "turma-")).delete()
        else:
            disc = Disciplina.objects.get(pk=_id_numerico(row_id, "disc-"))
            for modelo in (ProfessorDisciplina, PreferenciaDisciplina, CursoDisciplina):
                modelo.objects.filter(disciplina=disc).delete()
            disc.delete()
    else:
        raise ErroDominio("Tipo de registro desconhecido.")


def remover_conta(usuario: Usuario) -> None:
    prof = Professor.objects.filter(usuario=usuario).first()
    if prof:
        if Alocacao.objects.filter(professor=prof).exists():
            raise ErroDominio("Este professor possui aulas cadastradas. Remova as aulas antes do acesso.")
        for modelo in (Disponibilidade, ProfessorDisciplina, PreferenciaDisciplina):
            modelo.objects.filter(professor=prof).delete()
        prof.delete()
    usuario.delete()


# ---------- Views ----------

def _executar(acao, usuario=None) -> Response:
    """Executa a alteração em transação e devolve o estado atualizado ou uma mensagem amigável."""
    try:
        with transaction.atomic():
            acao()
    except (ValueError, TypeError):
        return Response({"detail": "Confira os valores informados."}, status=400)
    except ErroDominio as erro:
        return Response({"detail": str(erro)}, status=status.HTTP_400_BAD_REQUEST)
    except ValidationError as erro:
        return Response({"detail": " ".join(erro.messages)}, status=status.HTTP_400_BAD_REQUEST)
    except ProtectedError:
        return Response(
            {"detail": "Este registro está em uso por outros cadastros e não pode ser removido."},
            status=status.HTTP_409_CONFLICT,
        )
    except IntegrityError:
        return Response({"detail": "Já existe um cadastro com esses dados."}, status=status.HTTP_409_CONFLICT)
    except (Slot.DoesNotExist, Curso.DoesNotExist, Turma.DoesNotExist, Disciplina.DoesNotExist,
            Alocacao.DoesNotExist, Disponibilidade.DoesNotExist, Usuario.DoesNotExist):
        return Response({"detail": "Registro não encontrado."}, status=status.HTTP_404_NOT_FOUND)
    return Response(estado_completo(usuario))


class EstadoView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        get_token(request)
        if not getattr(request.user, "is_authenticated", False):
            return Response({"setup_required": not Usuario.objects.filter(papel=PapelUsuario.ADMIN).exists(),
                             "current_user": None, "accounts": [], "slots": [], "academic": [],
                             "allocations": [], "availability": [], "periodo_letivo": None,
                             "ultima_execucao": None})
        return Response(estado_completo(request.user))


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        email = str(request.data.get("email") or "").strip()
        usuario = Usuario.objects.filter(email__iexact=email, ativo=True).first()
        if usuario is None or not check_password(str(request.data.get("password") or ""), usuario.senha_hash):
            return Response({"motivo": "senha", "detail": "E-mail ou senha incorretos."}, status=400)
        if usuario.papel != request.data.get("role"):
            return Response({"motivo": "perfil", "papel": usuario.papel}, status=400)
        request.session.cycle_key()
        request.session[SESSION_KEY] = usuario.pk
        return Response(conta_ui(usuario))


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        request.session.flush()
        return Response({"detail": "Sessão encerrada."})


class ContasView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        primeiro = not Usuario.objects.filter(papel=PapelUsuario.ADMIN).exists()
        if not primeiro:
            require_role(request, "ADMIN")
        email = str(request.data.get("email") or "").strip().lower()
        papel = request.data.get("role")
        senha = str(request.data.get("password") or "")
        nome = str(request.data.get("name") or "").strip()
        if primeiro and papel != PapelUsuario.ADMIN:
            return Response({"detail": "Crie primeiro o administrador."}, status=400)
        if papel not in PapelUsuario.values or not email or len(senha) < 6:
            return Response({"detail": "Preencha e-mail, perfil e senha com pelo menos 6 caracteres."}, status=400)
        if papel == PapelUsuario.ADMIN and not primeiro:
            return Response({"detail": "Já existe um administrador."}, status=409)
        criado = {}

        def criar():
            validate_email(email)
            if Usuario.objects.filter(email__iexact=email).exists():
                raise ErroDominio("Já existe um acesso com este e-mail.")
            usuario = Usuario.objects.create(email=email, nome=nome, senha_hash=make_password(senha), papel=papel)
            if papel == PapelUsuario.PROFESSOR:
                Professor.objects.create(usuario=usuario, matricula=f"PROF{usuario.id:04d}")
            criado["usuario"] = usuario

        resposta = _executar(criar, request.user if not primeiro else None)
        if resposta.status_code == 200:
            usuario = criado["usuario"]
            if primeiro:
                request.session.cycle_key()
                request.session[SESSION_KEY] = usuario.pk
                resposta.data = estado_completo(usuario)
            resposta.data["conta"] = conta_ui(usuario)
        return resposta

    def put(self, request, conta_id: int):
        require_role(request, "ADMIN")

        def editar():
            usuario = Usuario.objects.get(pk=conta_id)
            email = str(request.data.get("email", usuario.email)).strip().lower()
            validate_email(email)
            if Usuario.objects.filter(email__iexact=email).exclude(pk=usuario.pk).exists():
                raise ErroDominio("Já existe um acesso com este e-mail.")
            usuario.email = email
            usuario.nome = str(request.data.get("name", usuario.nome)).strip()
            senha = request.data.get("password")
            if senha:
                if len(senha) < 6:
                    raise ErroDominio("Use pelo menos 6 caracteres na senha.")
                usuario.senha_hash = make_password(senha)
            usuario.full_clean()
            usuario.save()

        return _executar(editar, request.user)

    def delete(self, request, conta_id: int):
        require_role(request, "ADMIN")
        if conta_id == request.user.pk:
            return Response({"detail": "O administrador não pode remover o próprio acesso."}, status=400)
        return _executar(lambda: remover_conta(Usuario.objects.get(pk=conta_id)), request.user)


class RegistrosView(APIView):
    def post(self, request, section: str):
        require_role(request, "ADMIN", "COORDENADOR")
        if section not in SALVAR:
            return Response({"detail": "Tipo de registro desconhecido."}, status=404)
        return _executar(lambda: SALVAR[section](request.data, None), request.user)

    def put(self, request, section: str, row_id: str):
        require_role(request, "ADMIN", "COORDENADOR")
        if section not in SALVAR:
            return Response({"detail": "Tipo de registro desconhecido."}, status=404)
        return _executar(lambda: SALVAR[section](request.data, row_id), request.user)

    def delete(self, request, section: str, row_id: str):
        require_role(request, "ADMIN", "COORDENADOR")
        return _executar(lambda: remover(section, row_id), request.user)


class DisponibilidadeProfessorView(APIView):
    permission_classes = [AllowAny]

    def put(self, request):
        require_role(request, "PROFESSOR")
        if str(request.data.get("email", "")).lower() != request.user.email.lower():
            return Response({"detail": "Altere somente sua própria disponibilidade."}, status=403)

        def substituir():
            prof = _professor_por_email(request.user.email)
            periodo = periodo_ativo()
            desejados = {_id_numerico(s) for s in request.data.get("slotIds") or []}
            if Slot.objects.filter(pk__in=desejados).count() != len(desejados):
                raise ErroDominio("Um dos horários não existe mais. Atualize a página.")
            existentes = Disponibilidade.objects.filter(professor=prof, periodo_letivo=periodo)
            existentes.exclude(slot_id__in=desejados).delete()
            atuais = set(existentes.values_list("slot_id", flat=True))
            Disponibilidade.objects.bulk_create(
                Disponibilidade(professor=prof, slot_id=s, periodo_letivo=periodo) for s in desejados - atuais
            )
        return _executar(substituir, request.user)
