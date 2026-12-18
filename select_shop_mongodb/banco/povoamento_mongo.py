"""POVOAMENTO DO MONGODB (substitui o 03_povoamento.sql)

Rode na pasta do projeto:   python -m banco.povoamento
ATENÇÃO: apaga as collections do sistema e recria tudo com os dados de exemplo.

No PostgreSQL os gatilhos faziam parte do trabalho ao inserir os pedidos (baixar estoque, contar uso do cupom,
calcular totais). Aqui esse trabalho é feito explicitamente no final deste arquivo.
"""
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.mongo import conectar, para_bson
from app.repositorios import criptografar
from app.servicos import PedidoService


def numero(valor):
    """Número como Decimal (o Mongo guarda como Decimal128), preservando o None."""
    return None if valor is None else Decimal(str(valor))


# ------------------------------------------------------------------ Categoria: (id, nome, id_pai)
CATEGORIAS = [
    (1, "Eletrônicos", None), (2, "Moda", None), (3, "Casa e Decoração", None), (4, "Esportes", None),
    (5, "Celulares", 1), (6, "Notebooks", 1), (7, "Calçados", 2), (8, "Roupas", 2),
    (9, "Móveis", 3), (10, "Iluminação", 3), (11, "Fitness", 4),
]

# ------------------------------------------------------------------ Produto
CAMPOS_PRODUTO = ["sku", "nome", "descricao", "marca", "peso", "altura", "largura", "profundidade", "preco_custo",
                  "preco_venda", "desconto", "qtde_estoque", "tamanho", "cor", "id_categoria", "sku_produto_principal"]
NUMERICOS = {"peso", "altura", "largura", "profundidade", "preco_custo", "preco_venda", "desconto", "tamanho"}
TENIS = "Tênis de corrida com amortecimento e cabedal respirável"
CAMISETA = "Camiseta esportiva de secagem rápida em poliamida"
CELULAR = "Smartphone 6,5 polegadas, 128 GB, câmera tripla e 5G"
PRODUTOS = [
    # produtos principais
    (1, "Tênis Runner Pro", TENIS, "Velocity", 0.60, 12, 32, 14, 180.00, 399.90, 0, 0, None, None, 7, None),
    (5, "Camiseta Dry Fit", CAMISETA, "UrbanWear", 0.18, 2, 30, 25, 25.00, 69.90, 0, 0, None, None, 8, None),
    (8, "Smartphone X10 128GB", CELULAR, "TechOne", 0.19, 15.5, 7.5, 0.8, 1200.00, 1799.90, 0, 0, None, None, 5, None),
    (11, "Notebook Ultra 14", "Notebook 14 polegadas Full HD, 16 GB de RAM, SSD 512 GB", "TechOne", 1.40, 1.8, 32, 22,
     3200.00, 4299.00, 5, 15, None, None, 6, None),
    (12, "Sofá Retrátil 3 Lugares", "Sofá retrátil e reclinável em tecido suede", "CasaViva", 38.00, 90, 210, 95,
     1400.00, 2399.00, 0, 8, None, "Cinza", 9, None),
    (13, "Luminária de Mesa LED", "Luminária articulada com três níveis de brilho", "CasaViva", 0.70, 40, 15, 15,
     35.00, 89.90, 0, 70, None, "Branco", 10, None),
    (14, "Halter Emborrachado 5kg", "Halter hexagonal emborrachado de 5 kg (unidade)", "Velocity", 5.00, 12, 30, 12,
     45.00, 89.90, 0, 100, None, None, 11, None),
    (15, "Fone Bluetooth Pulse", "Fone sem fio com cancelamento de ruído e estojo", "TechOne", 0.25, 18, 16, 8,
     110.00, 249.90, 0, 55, None, "Preto", 1, None),
    # variações (a última coluna é o sku do produto principal)
    (2, "Tênis Runner Pro 40 Preto", TENIS, "Velocity", 0.58, 12, 31, 14, 180.00, 399.90, 0, 25, 40, "Preto", 7, 1),
    (3, "Tênis Runner Pro 42 Preto", TENIS, "Velocity", 0.62, 12, 32, 14, 180.00, 399.90, 0, 30, 42, "Preto", 7, 1),
    (4, "Tênis Runner Pro 42 Branco", TENIS, "Velocity", 0.62, 12, 32, 14, 180.00, 399.90, 15, 20, 42, "Branco", 7, 1),
    (6, "Camiseta Dry Fit Azul", CAMISETA, "UrbanWear", 0.18, 2, 30, 25, 25.00, 69.90, 0, 50, None, "Azul", 8, 5),
    (7, "Camiseta Dry Fit Preta", CAMISETA, "UrbanWear", 0.18, 2, 30, 25, 25.00, 69.90, 10, 60, None, "Preta", 8, 5),
    (9, "Smartphone X10 128GB Grafite", CELULAR, "TechOne", 0.19, 15.5, 7.5, 0.8, 1200.00, 1799.90, 10, 40, None,
     "Grafite", 5, 8),
    (10, "Smartphone X10 128GB Azul", CELULAR, "TechOne", 0.19, 15.5, 7.5, 0.8, 1200.00, 1799.90, 0, 35, None,
     "Azul", 5, 8),
]
# Foto: (id_foto, url, descricao, sku)
FOTOS = [
    (1, "runner_preto.jpg", "Tênis Runner Pro preto, vista lateral", 3),
    (2, "runner_preto.jpg", "Tênis Runner Pro preto, solado", 3),
    (3, "runner_branco.jpg", "Tênis Runner Pro branco, vista lateral", 4),
    (4, "dryfit_azul.jpg", "Camiseta Dry Fit azul, frente", 6),
    (5, "dryfit_preta.jpg", "Camiseta Dry Fit preta, frente", 7),
    (6, "x10_grafite.jpg", "Smartphone X10 grafite, traseira", 9),
    (7, "x10_grafite.jpg", "Smartphone X10 grafite, tela acesa", 9),
    (8, "x10_azul.jpg", "Smartphone X10 azul, traseira", 10),
    (9, "notebook.jpg", "Notebook Ultra 14 polegadas aberto", 11),
    (10, "sofa.jpg", "Sofá retrátil cinza em sala de estar", 12),
    (11, "luminaria.jpg", "Luminária de mesa LED acesa", 13),
    (12, "halter.jpg", "Halter emborrachado de 5 kg", 14),
    (13, "fone.jpg", "Fone Bluetooth Pulse preto com estojo", 15),
]
# Histórico de preço anterior: (data, sku, preço). O preço de hoje é acrescentado a todos os produtos.
HISTORICO = [
    ("2026-03-01", 3, 359.90), ("2026-07-01", 3, 379.90), ("2026-02-10", 9, 1999.90), ("2026-06-15", 9, 1899.90),
    ("2026-04-01", 11, 4599.00), ("2026-08-01", 11, 4399.00), ("2026-05-05", 12, 2599.00), ("2026-06-01", 15, 279.90),
]

# ------------------------------------------------------------------ Cliente: (id, nome, cpf, nascimento, sexo, email, senha, cadastro)
CLIENTES = [
    (1, "Mariana Oliveira Costa", "321.654.987-91", "1995-03-14", "Feminino", "mariana.costa@email.com", "mari@2026", "2025-11-20"),
    (2, "Rafael Mendes Lima", "456.123.789-55", "1990-07-02", "Masculino", "rafael.lima@email.com", "rafa#123", "2026-01-08"),
    (3, "Juliana Prado Rocha", "789.321.654-91", "1988-11-25", "Feminino", "ju.rocha@email.com", "ju*2026", "2026-02-17"),
    (4, "Carlos Eduardo Nunes", "147.258.369-82", "1985-01-30", "Masculino", "cadu.nunes@email.com", "cadu!456", "2026-03-05"),
    (5, "Beatriz Almeida Freitas", "258.369.147-37", "2000-09-09", "Feminino", "bia.freitas@email.com", "bia$789", "2026-05-22"),
    (6, "Thiago Ribeiro Santos", "369.147.258-37", "1998-12-18", "Masculino", "thiago.santos@email.com", "thi@go321", "2026-08-01"),
]
# Endereço: (id_endereco, id_cliente, tipo, logradouro, numero, bairro, complemento, cidade, estado, cep)
ENDERECOS = [
    (1, 1, "principal", "Rua das Palmeiras", 120, "Centro", "Apto 31", "Florianópolis", "SC", "88010000"),
    (2, 1, "trabalho", "Av. Beira Mar Norte", 980, "Agronômica", "Sala 504", "Florianópolis", "SC", "88025000"),
    (3, 2, "principal", "Rua XV de Novembro", 455, "Centro", None, "Blumenau", "SC", "89010000"),
    (4, 3, "principal", "Rua Marechal Deodoro", 78, "Centro", "Casa 2", "Curitiba", "PR", "80010000"),
    (5, 3, "entrega alternativa", "Av. Sete de Setembro", 2210, "Batel", "Bloco B", "Curitiba", "PR", "80230000"),
    (6, 4, "principal", "Rua dos Andradas", 640, "Centro Histórico", None, "Porto Alegre", "RS", "90020000"),
    (7, 5, "principal", "Rua Barão de Jaguara", 300, "Centro", "Apto 12", "Campinas", "SP", "13010000"),
    (8, 6, "principal", "Av. Higienópolis", 1500, "Centro", None, "Londrina", "PR", "86010000"),
]

# ------------------------------------------------------------------ Cupom: (id, código, valor, tipo, validade, usadas, permitidos)
CUPONS = [
    (1, "BEMVINDO10", 10.00, "percentual", "2026-12-31", 0, 100),
    (2, "DESC20REAIS", 20.00, "valor_fixo", "2026-12-31", 0, 50),
    (3, "BLACK25", 25.00, "percentual", "2026-11-30", 0, 2),      # só 2 usos: bom para testar o limite
    (4, "NATAL15", 15.00, "percentual", "2025-12-25", 0, 100),    # vencido: bom para testar a validade
]

# ------------------------------------------------------------------ Pedido
# (id, data_hora, frete, id_cliente, id_endereco, id_cupom, status final, pagamento, itens (sku, qtd), eventos)
# O status final é o que o SQL alcançava com os UPDATEs (e com o gatilho 06, nos pedidos com evento "entregue").
PEDIDOS = [
    (1, "2026-08-28 10:15", 25.00, 1, 1, 1, "entregue", ("cartao_credito", "Mastercard final 8821", 3),
     [(3, 1), (7, 2)],
     [("saiu_para_entrega", "2026-08-30 08:30"), ("em_transito", "2026-08-30 15:10"),
      ("em_rota_de_entrega", "2026-09-01 09:00"), ("entregue", "2026-09-01 14:25")]),
    (2, "2026-09-05 14:30", 18.90, 2, 3, None, "entregue", ("pix", "Chave PIX: loja@lojaexemplo.com.br", None),
     [(9, 1)],
     [("saiu_para_entrega", "2026-09-07 07:50"), ("em_transito", "2026-09-07 18:00"),
      ("em_rota_de_entrega", "2026-09-08 08:40"), ("entregue", "2026-09-08 11:15")]),
    (3, "2026-09-20 13:10", 14.50, 3, 4, None, "entregue", ("cartao_credito", "Visa final 1903", 2),
     [(15, 1), (13, 1)],
     [("saiu_para_entrega", "2026-09-22 10:00"), ("em_transito", "2026-09-22 20:30"),
      ("em_rota_de_entrega", "2026-09-24 08:10"), ("entregue", "2026-09-24 13:45")]),
    (4, "2026-10-04 09:05", 32.50, 3, 5, 2, "enviado", ("cartao_credito", "Visa final 5570", 10),
     [(11, 1)],
     [("saiu_para_entrega", "2026-10-07 10:00"), ("em_transito", "2026-10-08 06:45")]),
    (5, "2026-10-05 19:40", 45.00, 4, 6, None, "em_separacao", ("boleto", "Boleto venc. 2026-10-12 cod. 7788005", None),
     [(12, 1), (13, 2)], []),
    (6, "2026-10-06 11:20", 15.00, 5, 7, 3, "pago", ("pix", "Chave PIX: loja@lojaexemplo.com.br", None),
     [(10, 1)], []),
    (7, "2026-10-07 08:50", 12.00, 1, 2, 3, "cancelado", ("pix", "Chave PIX: loja@lojaexemplo.com.br", None),
     [(6, 3)], []),
    (8, "2026-10-08 16:00", 22.00, 6, 8, None, "aguardando_pagamento",
     ("boleto", "Boleto venc. 2026-10-13 cod. 7788008", None), [(14, 4), (4, 1)], []),
]


def montar_documentos():
    categorias = [{"id_categoria": i, "nome": n, "id_categoria_pai": pai} for i, n, pai in CATEGORIAS]

    produtos = {}
    for linha in PRODUTOS:
        p = {c: numero(v) if c in NUMERICOS else v for c, v in zip(CAMPOS_PRODUTO, linha)}
        p["ativo"] = True
        p["fotos"] = [{"id_foto": i, "url": url, "descricao": d} for i, url, d, sku in FOTOS if sku == p["sku"]]
        # o preço de hoje entra no histórico de todo produto (era o gatilho 05 ao inserir) + os preços antigos
        p["historico_preco"] = [{"data_vigencia": date.today(), "preco": p["preco_venda"]}] + [
            {"data_vigencia": date.fromisoformat(d), "preco": numero(preco)} for d, sku, preco in HISTORICO if sku == p["sku"]]
        produtos[p["sku"]] = p

    clientes = []
    for i, nome, cpf, nasc, sexo, email, senha, cadastro in CLIENTES:
        clientes.append({
            "id_cliente": i, "nome": nome, "cpf": cpf, "data_nascim": date.fromisoformat(nasc), "sexo": sexo,
            "email": email, "senha": criptografar(senha), "data_cadastro": date.fromisoformat(cadastro), "ativo": True,
            "enderecos": [{"id_endereco": e[0], "tipo": e[2], "logradouro": e[3], "numero": e[4], "bairro": e[5],
                           "complemento": e[6], "cidade": e[7], "estado": e[8], "cep": e[9]}
                          for e in ENDERECOS if e[1] == i]})

    cupons = {}
    for i, codigo, valor, tipo, validade, usadas, permitidas in CUPONS:
        cupons[i] = {"id_cupom": i, "codigo": codigo, "valor": numero(valor), "tipo_desconto": tipo,
                     "validade": date.fromisoformat(validade), "qtd_usadas": usadas, "qtd_usos_permitidos": permitidas}

    pedidos = []
    for i, data_hora, frete, id_cli, id_end, id_cupom, status, (tipo, dados, parcelas), itens, eventos in PEDIDOS:
        lista = []
        for sku, qtd in itens:
            p = produtos[sku]
            preco = (p["preco_venda"] * (1 - p["desconto"] / 100)).quantize(Decimal("0.01"), ROUND_HALF_UP)
            lista.append({"sku": sku, "nome": p["nome"], "cor": p["cor"], "tamanho": p["tamanho"],
                          "quantidade": qtd, "preco_unitario": preco})
        subtotal, desconto, total = PedidoService._calcular_totais(lista, numero(frete), cupons.get(id_cupom))
        pedidos.append({
            "id_pedido": i, "numero": 1000 + i, "data_hora": datetime.fromisoformat(data_hora), "status": status,
            "subtotal": subtotal, "frete": numero(frete), "desconto": desconto, "total": total,
            "id_cliente_entrega": id_cli, "id_endereco_entrega": id_end, "id_cupom": id_cupom, "itens": lista,
            "pagamento": {"tipo": tipo, "dados_especif": dados, "num_parcelas": parcelas,
                          "valor_parcelas": (total / parcelas).quantize(Decimal("0.01"), ROUND_HALF_UP) if parcelas else None},
            "eventos": [{"tipo_evento": t, "data_hora": datetime.fromisoformat(d)} for t, d in eventos]})

    # O que os gatilhos 02, 03 e 04 faziam ao inserir/cancelar pedidos: pedido válido baixa o estoque e conta o
    # uso do cupom; pedido cancelado devolve os dois (então, na prática, não conta).
    for pedido in pedidos:
        if pedido["status"] != "cancelado":
            for item in pedido["itens"]:
                produtos[item["sku"]]["qtde_estoque"] -= item["quantidade"]
            if pedido["id_cupom"] is not None:
                cupons[pedido["id_cupom"]]["qtd_usadas"] += 1
    return categorias, list(produtos.values()), clientes, list(cupons.values()), pedidos


def povoar():
    banco = conectar()
    categorias, produtos, clientes, cupons, pedidos = montar_documentos()
    for nome, documentos in [("categorias", categorias), ("produtos", produtos), ("clientes", clientes),
                             ("cupons", cupons), ("pedidos", pedidos)]:
        banco[nome].drop()
        banco[nome].insert_many([para_bson(d) for d in documentos])
        print(f"{nome}: {len(documentos)} documentos")

    # índices únicos (o equivalente às chaves primárias e UNIQUE do SQL) e um índice para buscar pedidos por cliente
    banco.categorias.create_index("id_categoria", unique=True)
    banco.produtos.create_index("sku", unique=True)
    banco.clientes.create_index("id_cliente", unique=True)
    banco.clientes.create_index("cpf", unique=True)
    banco.cupons.create_index("id_cupom", unique=True)
    banco.cupons.create_index("codigo", unique=True)
    banco.pedidos.create_index("id_pedido", unique=True)
    banco.pedidos.create_index("id_cliente_entrega")

    # contadores: o próximo proximo_id() continua depois dos dados de exemplo (era o setval do SQL)
    banco.contadores.drop()
    banco.contadores.insert_many([
        {"_id": "sku", "seq": max(p["sku"] for p in produtos)},
        {"_id": "id_cliente", "seq": max(c["id_cliente"] for c in clientes)},
        {"_id": "id_endereco", "seq": max(e[0] for e in ENDERECOS)},
        {"_id": "id_pedido", "seq": max(p["id_pedido"] for p in pedidos)},
        {"_id": "numero_pedido", "seq": max(p["numero"] for p in pedidos) - 1000}])
    print("contadores e índices criados.")


if __name__ == "__main__":
    povoar()