from django.db import models
from django.db.models import CheckConstraint, Q, UniqueConstraint
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone
# Create your models here.

class GerenteManager(BaseUserManager):
    def create_user(self, cpf, password=None, **extra_fields):
        if not cpf:
            raise ValueError("O CPF é obrigatório.")

        gerente = self.model(cpf=cpf, **extra_fields)
        gerente.set_password(password)
        gerente.save(using=self._db)
        return gerente

    def create_superuser(self, cpf, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superusuário precisa ter is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superusuário precisa ter is_superuser=True.")

        return self.create_user(cpf, password, **extra_fields)

class Gerente(AbstractUser):
    id = models.BigAutoField(primary_key=True)  # id_gerente
    data_efetivacao = models.DateTimeField(auto_now_add=True)
    salario = models.DecimalField(max_digits=10, decimal_places=2)
    nome = models.CharField(max_length=50)
    cpf = models.CharField(max_length=11, unique=True)
    tel = models.CharField(max_length=15, unique=True)
    username = None
    USERNAME_FIELD = "cpf"
    REQUIRED_FIELDS = ["nome", "tel", "salario"]

    objects = GerenteManager()
    
    class Meta:
        db_table = 'gerente'
        ordering = ['nome']
        constraints = [
            CheckConstraint(check=Q(salario__gte=0), name='gerente_salario_nao_negativo'),
        ]

    def __str__(self):
        return self.nome





class Funcionario(models.Model):
    """Usuário interno cadastrado pelo gerente: garçom, cozinha ou bar."""

    class Cargo(models.TextChoices):
        GARCOM = 'GARCOM', 'Garçom'
        COZINHA = 'COZINHA', 'Cozinha'
        BAR = 'BAR', 'Bar'

    id = models.BigAutoField(primary_key=True)  # id_funcionario
    data_efetivacao = models.DateTimeField(auto_now_add=True)
    nome = models.CharField(max_length=50)
    tel = models.CharField(max_length=15, unique=True)
    cpf = models.CharField(max_length=11, unique=True)
    salario = models.DecimalField(max_digits=10, decimal_places=2)
    cargo = models.CharField(max_length=10, choices=Cargo.choices, default=Cargo.GARCOM)
    # Guarda somente o hash da senha. Vazio significa que o gerente ainda não definiu uma.
    senha = models.CharField(max_length=128, blank=True, default='')
    # Funcionário inativo continua no histórico, mas não consegue entrar no sistema.
    ativo = models.BooleanField(default=True)
    gerente = models.ForeignKey(
        Gerente,
        on_delete=models.PROTECT,
        related_name='funcionarios',
        db_column='id_gerente',
    )

    # O Django REST Framework consulta este atributo para saber se há alguém logado.
    is_authenticated = True

    class Meta:
        db_table = 'funcionario'
        ordering = ['nome']
        constraints = [
            CheckConstraint(check=Q(salario__gte=0), name='funcionario_salario_nao_negativo'),
        ]

    def __str__(self):
        return f'{self.nome} ({self.get_cargo_display()})'

    def definir_senha(self, senha):
        self.senha = make_password(senha)

    def conferir_senha(self, senha):
        if not self.senha:
            return False
        return check_password(senha, self.senha)


class Mesa(models.Model):
    class Status(models.TextChoices):
        LIVRE = 'LIVRE', 'Livre'
        OCUPADA = 'OCUPADA', 'Ocupada'
        RESERVADA = 'RESERVADA', 'Reservada'
        INATIVA = 'INATIVA', 'Inativa'
        AGRUPADA = 'AGRUPADA', 'Agrupada'

    id = models.BigAutoField(primary_key=True)  # id_mesa
    # Número exibido nas telas e escolhido pelo gerente; o id continua interno.
    numero_mesa = models.PositiveIntegerField(unique=True)
    capacidade = models.PositiveIntegerField()
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.LIVRE,
    )
    mesa_agrupada = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mesas_agrupadas',
        db_column='id_mesa_agrupada',
    )
    gerente = models.ForeignKey(
        Gerente,
        on_delete=models.PROTECT,
        related_name='mesas',
        db_column='id_gerente',
    )
    garcom = models.ForeignKey(
        Funcionario,
        on_delete=models.PROTECT,
        related_name='mesas',
        db_column='id_garcom',
    )

    class Meta:
        db_table = 'mesa'
        ordering = ['numero_mesa']
        indexes = [
            models.Index(fields=['gerente', 'status']),
            models.Index(fields=['garcom', 'status']),
        ]

    def __str__(self):
        return f'Mesa {self.numero_mesa} ({self.capacidade} lugares - {self.get_status_display()})'

    @property
    def capacidade_total(self):
        # Soma a capacidade desta mesa com a de todas as mesas filhas
        capacidade_filhas = sum(m.capacidade for m in self.mesas_agrupadas.all())
        return self.capacidade + capacidade_filhas

    @property
    def is_principal(self):
        # Retorna True se existirem mesas agrupadas a ela
        return self.mesas_agrupadas.exists()

class Reserva(models.Model):
    mesa = models.ForeignKey('Mesa', on_delete=models.CASCADE, related_name='reservas')
    mesas_agrupadas = models.ManyToManyField(Mesa, blank=True, related_name='reservas_agrupadas')
    
    cliente_nome = models.CharField(max_length=150)
    cliente_telefone = models.CharField(max_length=20, blank=True, null=True)
    data_reserva = models.DateField()
    hora_reserva = models.TimeField()
    criado_em = models.DateTimeField(auto_now_add=True)
    ativa = models.BooleanField(default=True) 

    def __str__(self):
        return f"Reserva de {self.cliente_nome} - Mesa {self.mesa.id}"
    
class Cozinha(models.Model):
    id = models.BigAutoField(primary_key=True)  # id_cozinha
    nome = models.CharField(max_length=50, default='Principal')

    class Meta:
        db_table = 'cozinha'
        ordering = ['nome']

    def __str__(self):
        return self.nome

class Comanda(models.Model):
    id = models.BigAutoField(primary_key=True)
    cpf = models.CharField(max_length=11)
    telefone = models.CharField(max_length=15)
    ativa = models.BooleanField(default=True)
    data_abertura = models.DateTimeField(auto_now_add=True)
    data_fechamento = models.DateTimeField(null=True,blank=True)
    valor_total = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True)
    mesa = models.ForeignKey(
        Mesa,
        on_delete=models.PROTECT,
        related_name='comandas',
        db_column='id_mesa',
    )

    # Add garçom da comanda para proteger o histórico
    garcom = models.ForeignKey(
        Funcionario,
        on_delete=models.PROTECT,
        related_name='comandas_atendidas',
        db_column='id_garcom',
        null=True, 
        blank=True
    )
    class Meta:
        db_table = 'comanda'
        ordering = ['-data_abertura']
        # Índices para garantir consultas rápidas no histórico
        indexes = [
            models.Index(fields=['ativa', 'data_fechamento']),
            models.Index(fields=['mesa']),
            models.Index(fields=['garcom']),
        ]

        # A abertura valida a comanda ativa com a mesa bloqueada na transação.
        # MySQL não suporta UniqueConstraint com condition.


    def __str__(self):
        return f'Comanda #{self.id} -Mesa {self.mesa_id}'

class Solicitacao(models.Model):
    class TipoSolicitacao(models.TextChoices):
        ATENDIMENTO = 'ATENDIMENTO', 'atendimento'
        FECHAMENTO = 'FECHAMENTO', 'fechamento'

    class StatusSolicitacao(models.TextChoices):
        PENDENTE = 'PENDENTE', 'Pendente'
        ATENDIDA = 'ATENDIDA', 'Atendida'
        CANCELADA = 'CANCELADA', 'Cancelada'

    id = models.BigAutoField(primary_key=True)
    tipo = models.CharField(max_length=11,choices=TipoSolicitacao.choices,)
    status = models.CharField(max_length=10,choices=StatusSolicitacao.choices,default=StatusSolicitacao.PENDENTE,)
    data_solicitacao = models.DateTimeField(auto_now_add=True)
    comanda = models.ForeignKey(
        Comanda,
        on_delete=models.PROTECT,
        related_name='solicitacoes',
        db_column='id_comanda',
    )

    class Meta:
        db_table = 'solicitacao'
        ordering = ['data_solicitacao']
        indexes = [
            models.Index(fields=['status', 'data_solicitacao']),
            models.Index(fields=['comanda', 'status']), 
        ]

    def __str__(self):
        return (
            f'{self.get_tipo_display()} - ' 
            f'Comanda {self.comanda_id} - {self.status}'
        )


class Pedido(models.Model):
    id = models.BigAutoField(primary_key=True)  # id_pedido
    concluido = models.BooleanField(default=False)
    data_pedido = models.DateTimeField(auto_now_add=True)
    comanda = models.ForeignKey(
        Comanda,
        on_delete=models.PROTECT,
        related_name='pedidos',
        db_column='id_comanda',
    )

    # No banco, id da cozinha n pode ser null
    cozinha = models.ForeignKey(
        Cozinha,
        on_delete=models.PROTECT,
        related_name='pedidos',
        db_column='id_cozinha',
    )

    class Meta:
        db_table = 'pedido'
        ordering = ['-data_pedido']
        indexes = [
            models.Index(fields=['comanda', 'concluido']),
            models.Index(fields=['cozinha', 'concluido']),
        ]

    def __str__(self):
        return f'Pedido #{self.id} - Comanda {self.comanda_id}'


class Categoria(models.Model):
    class TipoCategoria(models.TextChoices):
        PRATO = 'PRATO', 'Prato'
        BEBIDA = 'BEBIDA', 'Bebida'

    id = models.BigAutoField(primary_key=True)  # id_categoria
    nome = models.CharField(max_length=50, unique=True)
    tipo_categoria = models.CharField(
        max_length=10,
        choices=TipoCategoria.choices,
    )

    class Meta:
        db_table = 'categoria'
        verbose_name_plural = 'Categorias'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Item(models.Model):
    class PontoCarne(models.TextChoices):
        MAL_PASSADO = 'MAL PASSADO', 'Mal Passado'
        NO_PONTO = 'NO PONTO', 'No Ponto'
        BEM_PASSADO = 'BEM PASSADO', 'Bem Passado'

    id = models.BigAutoField(primary_key=True)  # id_item
    nome = models.CharField(max_length=50)
    descricao = models.TextField(blank=True, default='')
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    disponivel = models.BooleanField(default=True)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name='itens',
        db_column='id_categoria',
    )
    gerente = models.ForeignKey(
        Gerente,
        on_delete=models.PROTECT,
        related_name='itens',
        db_column='id_gerente',
    )
    imagem = models.ImageField(upload_to='itens/', blank=True, default='itens/default.png')  

    # Atributos de Prato (null/blank para bebidas)
    peso = models.FloatField(null=True, blank=True)
    tempo_preparo_minutos = models.PositiveIntegerField(null=True, blank=True)
    ponto_carne = models.CharField(
        max_length=20,
        choices=PontoCarne.choices,
        null=True,
        blank=True,
    )

    # Atributos de Bebida (null/blank para pratos)
    teor_alcoolico = models.FloatField(null=True, blank=True)
    volume_ml = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        db_table = 'item'
        ordering = ['nome']
        constraints = [
            CheckConstraint(check=Q(preco_unitario__gt=0), name='item_preco_positivo'),
            # Validação condicional simples no banco (opcional, mais forte no clean/save)
        ]
        indexes = [
            models.Index(fields=['gerente']),
        ]

    def __str__(self):
        return f'{self.nome} ({self.categoria.nome})'

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        # A validação do campo já informa se a categoria está ausente ou é inválida.
        try:
            categoria = self.categoria
        except Categoria.DoesNotExist:
            return

        if categoria.tipo_categoria == Categoria.TipoCategoria.PRATO:
            if self.peso is None or self.peso < 1:
                raise ValidationError({'peso': 'O peso é obrigatório para pratos e deve ser de no mínimo 1g.'})
            if self.tempo_preparo_minutos is None or self.tempo_preparo_minutos < 1:
                raise ValidationError({'tempo_preparo_minutos': 'O tempo de preparo é obrigatório e deve ser de no mínimo 1 minuto.'})
            
            # Bebida fields devem ser None
            self.teor_alcoolico = None
            self.volume_ml = None

        elif categoria.tipo_categoria == Categoria.TipoCategoria.BEBIDA:
            if self.teor_alcoolico is None or not 0 <= self.teor_alcoolico <= 100:
                raise ValidationError({'teor_alcoolico': 'Informe um teor alcoólico entre 0 e 100%. Use 0 para bebidas sem álcool.'})
            if self.volume_ml is None or self.volume_ml < 1:
                raise ValidationError({'volume_ml': 'O volume é obrigatório para bebidas e deve ser de no mínimo 1 ml.'})
           
            # Prato fields devem ser None
            self.peso = None
            self.tempo_preparo_minutos = None
            self.ponto_carne = None

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ItensPedido(models.Model):
    """Tabela intermediária Pedido ↔ Item com campos extras."""

    class Status(models.TextChoices):
        EM_PREPARO = 'EM_PREPARO', 'Em preparo'
        PRONTO = 'PRONTO', 'Pronto'
        ENTREGUE = 'ENTREGUE', 'Entregue'

    item = models.ForeignKey(
        Item,
        on_delete=models.PROTECT,
        related_name='itens_pedido',
        db_column='id_item',
    )
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name='itens_pedido',
        db_column='id_pedido',
    )
    preco = models.DecimalField(max_digits=10, decimal_places=2)  # preço no momento do pedido
    nome_item_registrado = models.CharField(max_length=50, blank=True, default="")  # nome do item no momento do pedido
    preco_original = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  
    promocao_aplicada = models.ForeignKey(
        "Promocao",
        on_delete=models.PROTECT,
        related_name='vendas',
        db_column='id_promocao_aplicada',
        blank=True,
        null=True,
    )
    nome_promocao_registrada = models.CharField(max_length=50, blank=True, default="") 
    quantidade = models.PositiveIntegerField()
    observacoes = models.TextField(blank=True, default="")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.EM_PREPARO,)

    class Meta:
        db_table = 'itens_pedido'
        constraints = [
            CheckConstraint(check=Q(preco__gt=0), name='itens_pedido_preco_positivo'),
            CheckConstraint(check=Q(quantidade__gt=0), name='itens_pedido_qtd_positiva'),
        ]
        indexes = [
            models.Index(fields=['pedido']),
            models.Index(fields=['item']),
        ]

    def __str__(self):
        return f'{self.quantidade}x {self.item} no Pedido #{self.pedido_id}'


class Promocao(models.Model):
    id = models.BigAutoField(primary_key=True)  # id_promocao
    nome = models.CharField(max_length=50, blank=False)
    desconto_percentual = models.FloatField()  # ex: 10.0 para 10%
    data_inicio = models.DateTimeField()
    data_fim = models.DateTimeField()
    descricao = models.TextField(blank=True, default="")
    removida_em = models.DateTimeField(null=True, blank=True)
    gerente = models.ForeignKey(
        Gerente,
        on_delete=models.PROTECT,
        related_name='promocoes',
        db_column='id_gerente',
    )

    class Meta:
        db_table = 'promocao'
        ordering = ['-data_inicio']
        constraints = [
            CheckConstraint(
                check=Q(data_fim__gt=models.F('data_inicio')),
                name='promocao_data_fim_apos_inicio',
            ),
            CheckConstraint(
                check=Q(desconto_percentual__gt=0, desconto_percentual__lt=100),
                name='promocao_percentual_valido',
            ),
        ]

    def __str__(self):
        return f'Promoção #{self.id} -> {self.nome} ({self.desconto_percentual}%)'


class ItensPromocao(models.Model):
    """Tabela intermediária Item ↔ Promocao com data."""
    item = models.ForeignKey(
        Item,
        on_delete=models.PROTECT,
        related_name='itens_promocao',
        db_column='id_item',
    )
    promocao = models.ForeignKey(
        Promocao,
        on_delete=models.CASCADE,
        related_name='itens_promocao',
        db_column='id_promocao',
    )
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'itens_promocao'
        constraints = [
            UniqueConstraint(fields=['item', 'promocao'], name='unique_item_promocao'),
        ]
        indexes = [
            models.Index(fields=['promocao']),
            models.Index(fields=['item']),
        ]

    def __str__(self):
        return f'{self.item} na {self.promocao}'

class Pagamento(models.Model):
    class FormaPagamento(models.TextChoices):
        DINHEIRO = 'DINHEIRO','Dinheiro'
        PIX= 'PIX','Pix'
        CREDITO = 'CREDITO','Cartão de crédito' 
        DEBITO = 'DEBITO','Cartão de débito' 

    id = models.BigAutoField(primary_key=True)
    comanda= models.ForeignKey(
        Comanda,
        on_delete=models.PROTECT,
        related_name='pagamentos',
        db_column='id_comanda',
    )
    valor = models.DecimalField(max_digits=10,decimal_places=2)
    forma_pagamento = models.CharField( max_length=10, choices=FormaPagamento.choices)
    data_pagamento=models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'pagamento'
        ordering = ['-data_pagamento']
        constraints = [CheckConstraint(check=Q(valor__gt=0),name='pagamento_valor_positivo',),]

    def __str__(self):
        return f'Pagamento #{self.id} - Comanda {self.comanda_id}'