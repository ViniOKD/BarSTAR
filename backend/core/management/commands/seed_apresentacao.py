from datetime import datetime, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.models import (
    Categoria, Comanda, Cozinha, Funcionario, Gerente, Item, ItensPedido,
    Mesa, Pagamento, Pedido, Solicitacao,
)

CPF_DEMO = '99999999999'
TELEFONE_DEMO = '11999999999'
SENHA_DEMO = 'barstar123'
CPF_GERENTE_PRINCIPAL = '12345678901'
CPF_GERENTE_APRESENTACAO = '55544433380'
CPF_GARCOM_APRESENTACAO = '77766655500'
NOME_ITEM_APRESENTACAO = 'Cerveja Artesanal Teste'


class Command(BaseCommand):
    help = 'Cria comandas de apresentação para demonstrar o dashboard compartilhado.'

    @transaction.atomic
    def handle(self, *args, **options):
        gerente = Gerente.objects.filter(cpf=CPF_GERENTE_PRINCIPAL).first()
        if gerente is None:
            raise CommandError('Gerente principal não encontrado. Rode as migrations/seeding inicial.')

        mesa_principal = Mesa.objects.filter(gerente=gerente).order_by('numero_mesa').first()
        if mesa_principal is None:
            raise CommandError('Nenhuma mesa do gerente principal. Rode as migrations/seeding inicial.')

        cozinha = Cozinha.objects.first()
        if cozinha is None:
            raise CommandError('Nenhuma cozinha cadastrada. Rode as migrations/seeding inicial.')

        garcom_principal = Funcionario.objects.filter(
            gerente=gerente, cargo=Funcionario.Cargo.GARCOM,
        ).first()

        gerente_apresentacao = Gerente.objects.filter(cpf=CPF_GERENTE_APRESENTACAO).first()
        if gerente_apresentacao is None:
            gerente_apresentacao = Gerente.objects.create_user(
                cpf=CPF_GERENTE_APRESENTACAO,
                password=SENHA_DEMO,
                nome='Gerente Apresentação',
                tel='11955553333',
                salario=Decimal('5000.00'),
            )

        garcom_apresentacao = Funcionario.objects.filter(cpf=CPF_GARCOM_APRESENTACAO).first()
        if garcom_apresentacao is None:
            garcom_apresentacao = Funcionario(
                cpf=CPF_GARCOM_APRESENTACAO,
                nome='Garçom Apresentação',
                tel='11955557777',
                salario=Decimal('2500.00'),
                cargo=Funcionario.Cargo.GARCOM,
                gerente=gerente_apresentacao,
            )
            garcom_apresentacao.definir_senha(SENHA_DEMO)
            garcom_apresentacao.save()

        mesa_apresentacao, _ = Mesa.objects.get_or_create(
            numero_mesa=10102,
            defaults={
                'capacidade': 4,
                'gerente': gerente_apresentacao,
                'garcom': garcom_apresentacao,
            },
        )

        categoria = Categoria.objects.get_or_create(
            nome='Cervejas',
            defaults={'tipo_categoria': Categoria.TipoCategoria.BEBIDA},
        )[0]
        item_apresentacao, _ = Item.objects.get_or_create(
            nome=NOME_ITEM_APRESENTACAO,
            defaults={
                'preco_unitario': Decimal('18.00'),
                'categoria': categoria,
                'gerente': gerente_apresentacao,
                'volume_ml': 500,
                'teor_alcoolico': 5,
                'disponivel': False,
            },
        )

        itens = {}
        for nome in (
            'Heineken 600ml',
            'Caipirinha de Limão',
            'Batata Frita Grande',
            'Bolinho de Bacalhau (8 unid.)',
            'Stella Artois 600ml',
            'Filé à Parmegiana',
        ):
            item = Item.objects.filter(nome=nome).first()
            if item is None:
                raise CommandError(
                    f'Produto "{nome}" não encontrado. Rode as migrations/seeding inicial.'
                )
            itens[nome] = item

        # Remove apenas as comandas criadas por este comando antes de recriar.
        antigas = Comanda.objects.filter(cpf=CPF_DEMO)
        Solicitacao.objects.filter(comanda__in=antigas).delete()
        Pagamento.objects.filter(comanda__in=antigas).delete()
        Pedido.objects.filter(comanda__in=antigas).delete()
        antigas.delete()

        hoje = timezone.localdate()
        grupos = [
            ([itens['Heineken 600ml'], itens['Caipirinha de Limão']], 5, mesa_apresentacao, garcom_apresentacao),
            ([itens['Batata Frita Grande'], itens['Bolinho de Bacalhau (8 unid.)']], 5, mesa_principal, garcom_principal),
            ([itens['Heineken 600ml'], item_apresentacao], 5, mesa_principal, garcom_principal),
            ([itens['Stella Artois 600ml'], itens['Filé à Parmegiana']], 5, mesa_principal, garcom_principal),
        ]

        criadas = []
        dia = 1
        for produtos, quantidade, mesa, garcom in grupos:
            for _ in range(quantidade):
                fechamento = timezone.make_aware(
                    datetime.combine(hoje - timedelta(days=dia), time(20, 0))
                )
                total = sum((produto.preco_unitario for produto in produtos), Decimal('0.00'))
                comanda = Comanda.objects.create(
                    cpf=CPF_DEMO,
                    telefone=TELEFONE_DEMO,
                    mesa=mesa,
                    ativa=False,
                    data_fechamento=fechamento,
                    valor_total=total,
                    garcom=garcom,
                )
                Comanda.objects.filter(pk=comanda.pk).update(
                    data_abertura=fechamento - timedelta(hours=2)
                )
                pedido = Pedido.objects.create(
                    comanda=comanda, cozinha=cozinha, concluido=True,
                )
                for produto in produtos:
                    ItensPedido.objects.create(
                        pedido=pedido,
                        item=produto,
                        quantidade=1,
                        preco=produto.preco_unitario,
                        nome_item_registrado=produto.nome,
                        status=ItensPedido.Status.ENTREGUE,
                    )
                criadas.append(comanda)
                dia += 1

        self.stdout.write(self.style.SUCCESS(
            f'{len(criadas)} comandas de apresentação criadas (CPF {CPF_DEMO}). '
            f'Mesa de outro gerente: {mesa_apresentacao.numero_mesa}. '
            f'Produto de outro gerente: {item_apresentacao.nome}.'
        ))
