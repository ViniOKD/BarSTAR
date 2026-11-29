from datetime import datetime, time

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound, ValidationError

from core.models import Comanda, Mesa
from .mesas import erro_de_reserva_na_abertura, tem_comanda_ativa

# Fachada das comandas: as views chamam estas funções e não precisam saber
# de bloqueios, transações ou das regras de mesa e reserva.

MESA_INEXISTENTE = "Mesa informada não existe no sistema."


@transaction.atomic
def abrir_comanda(*, id_mesa, cpf, telefone):
    # Bloqueia a mesa até terminar a abertura, evitando comandas simultâneas.
    mesa = Mesa.objects.select_for_update().filter(id=id_mesa).first()
    if mesa is None:
        raise NotFound({"erro": MESA_INEXISTENTE})

    if mesa.status == Mesa.Status.INATIVA:
        raise ValidationError({"erro": "Mesa não está ativa e não pode receber novas comandas."})

    if mesa.status == Mesa.Status.OCUPADA or tem_comanda_ativa(mesa):
        raise ValidationError({
            "erro": "Esta mesa já possui uma comanda em andamento. Procure o garçom para fechar a comanda atual.",
        })

    # Perto do horário de uma reserva, só libera a partir da tolerância.
    erro_reserva = erro_de_reserva_na_abertura(mesa)
    if erro_reserva:
        raise ValidationError({"erro": erro_reserva})

    return Comanda.objects.create(cpf=cpf, telefone=telefone, mesa=mesa, ativa=True)


def buscar_comanda_ativa(*, id_mesa):
    # Devolve a mesa e a comanda ativa dela (ou None, se não houver).
    mesa = Mesa.objects.filter(id=id_mesa).first()
    if mesa is None:
        raise NotFound({"erro": MESA_INEXISTENTE})

    comanda = (
        Comanda.objects
        .filter(mesa=mesa, ativa=True)
        .select_related("mesa")
        .prefetch_related("pedidos__itens_pedido__item")
        .order_by("-data_abertura")
        .first()
    )
    return mesa, comanda


def _data_do_filtro(valor, campo):
    try:
        data = parse_date(valor)
    except ValueError:  # formato certo, mas dia inexistente (ex.: 2026-02-30)
        data = None
    if data is None:
        raise ValidationError({campo: "Data inválida. Use o formato AAAA-MM-DD."})
    return data


def filtrar_historico(*, data_inicio=None, data_fim=None, numero_mesa=None, garcom=None):
    # Comandas já fechadas, do fechamento mais recente para o mais antigo.
    comandas = Comanda.objects.filter(ativa=False)

    # As datas do filtro são dias no fuso local do bar, como no relatório de vendas.
    if data_inicio:
        inicio = timezone.make_aware(datetime.combine(_data_do_filtro(data_inicio, "data_inicio"), time.min))
        comandas = comandas.filter(data_fechamento__gte=inicio)

    if data_fim:
        fim = timezone.make_aware(datetime.combine(_data_do_filtro(data_fim, "data_fim"), time.max))
        comandas = comandas.filter(data_fechamento__lte=fim)

    if numero_mesa:
        # O gerente filtra pelo número que vê na tela, não pelo id interno.
        comandas = comandas.filter(mesa__numero_mesa=numero_mesa)

    if garcom:
        comandas = comandas.filter(garcom__nome__icontains=garcom)

    return comandas.order_by(F("data_fechamento").desc(nulls_last=True), "-data_abertura")
