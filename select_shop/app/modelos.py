"""Classes que descrevem os dados que o navegador envia nos formulários.

O FastAPI usa estas classes para converter o JSON recebido em objetos Python
"""
from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class ProdutoEntrada(BaseModel):
    nome: str | None = None
    descricao: str | None = None
    marca: str | None = None
    peso: Decimal | None = None
    altura: Decimal | None = None
    largura: Decimal | None = None
    profundidade: Decimal | None = None
    preco_custo: Decimal | None = None
    preco_venda: Decimal | None = None
    desconto: Decimal | None = None
    qtde_estoque: int | None = None
    tamanho: Decimal | None = None
    cor: str | None = None
    id_categoria: int | None = None
    sku_produto_principal: int | None = None


class ClienteEntrada(BaseModel):
    nome: str | None = None
    cpf: str | None = None
    data_nascim: date | None = None
    sexo: str | None = None
    email: str | None = None
    senha: str | None = None


class EnderecoEntrada(BaseModel):
    tipo: str | None = None
    logradouro: str | None = None
    numero: int | None = None
    bairro: str | None = None
    complemento: str | None = None
    cidade: str | None = None
    estado: str | None = None
    cep: str | None = None


class ItemEntrada(BaseModel):
    sku: int | None = None
    quantidade: int | None = None


class PedidoEntrada(BaseModel):
    id_cliente: int | None = None
    id_endereco: int | None = None
    codigo_cupom: str | None = None
    forma_pagamento: str | None = None        # cartao_credito, pix ou boleto
    parcelas: int | None = None               # só para cartão de crédito
    dados_pagamento: str | None = None        # ex.: final do cartão, chave PIX
    itens: list[ItemEntrada] = []


class EventoEntrada(BaseModel):
    tipo_evento: str | None = None
