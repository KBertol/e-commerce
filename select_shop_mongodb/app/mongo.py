"""Conexão com o MongoDB (substitui a nossa antiga função conectar() do PostgreSQL).
"""
import os
from datetime import date, datetime
from decimal import Decimal

from bson.decimal128 import Decimal128
from dotenv import load_dotenv
from pymongo import MongoClient, ReturnDocument

load_dotenv()  # lê o arquivo .env

_cliente = None


def conectar():
    """Devolve o banco de dados. O MongoClient é criado uma vez só e reaproveitado."""
    global _cliente
    if _cliente is None:
        _cliente = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"),
                               serverSelectionTimeoutMS=5000)
    return _cliente[os.getenv("MONGO_DB", "ecommerce")]


def proximo_id(nome):
    """Substitui o nosso SERIAL: devolve 1, 2, 3... para a sequência `nome`.

    Cada sequência (ex.: "sku", "id_cliente", "id_pedido") é um documento na collection `contadores`.
    """
    doc = conectar().contadores.find_one_and_update(
        {"_id": nome}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER)
    return doc["seq"]


def para_bson(valor):
    """Decimal -> Decimal128 e date -> datetime (meia-noite). Outros valores passam direto."""
    if isinstance(valor, Decimal):
        return Decimal128(valor)
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return datetime(valor.year, valor.month, valor.day)
    if isinstance(valor, list):
        return [para_bson(v) for v in valor]
    if isinstance(valor, dict):
        return {k: para_bson(v) for k, v in valor.items()}
    return valor


def de_bson(valor):
    """Decimal128 -> Decimal. Outros valores passam direto."""
    if isinstance(valor, Decimal128):
        return valor.to_decimal()
    if isinstance(valor, list):
        return [de_bson(v) for v in valor]
    if isinstance(valor, dict):
        return {k: de_bson(v) for k, v in valor.items()}
    return valor