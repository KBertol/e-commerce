"""CAMADA DE PERSISTÊNCIA"""

import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

import bcrypt

from app.mongo import conectar, de_bson, para_bson, proximo_id


class Repositorio: 
    """Base: cada repositório cuida de uma collection (o equivalente a uma tabela)."""
    nome_colecao = None   

    @property
    def colecao(self):
        return conectar()[self.nome_colecao]

# ------------------------------------------------------------------ Categoria
class CategoriaRepository(Repositorio):
    nome_colecao = "categorias"

    def listar(self):
        """Categorias raiz seguidas das suas subcategorias."""
        categorias = list(self.colecao.find({}, {"_id": 0}))
        nomes = {c["id_categoria"]: c["nome"] for c in categorias}
        for c in categorias:
            c["nome_pai"] = nomes.get(c["id_categoria_pai"])
        # mesma ordem do ORDER BY antigo: agrupa pelo nome da raiz, a raiz vem antes das filhas, depois por nome
        return sorted(categorias, key=lambda c: (c["nome_pai"] or c["nome"], c["nome_pai"] is not None, c["nome"]))

# ------------------------------------------------------------------ Produto
CAMPOS_PRODUTO = ["nome", "descricao", "marca", "peso", "altura", "largura", "profundidade", "preco_custo",
                  "preco_venda", "desconto", "qtde_estoque", "tamanho", "cor", "id_categoria",
                  "sku_produto_principal"]


class ProdutoRepository(Repositorio):
    nome_colecao = "produtos"

    def _consultar(self, filtro):
        """find com $lookup: traz o nome da categoria e do produto principal (era o JOIN do SQL)."""
        pipeline = [
            {"$match": filtro},
            {"$sort": {"sku": 1}},
            {"$lookup": {"from": "categorias", "localField": "id_categoria",
                         "foreignField": "id_categoria", "as": "categoria"}},
            {"$lookup": {"from": "produtos", "localField": "sku_produto_principal",
                         "foreignField": "sku", "as": "principal"}},
        ]
        return [self._formatar(doc) for doc in self.colecao.aggregate(pipeline)]

    @staticmethod
    def _formatar(doc):
        """Deixa o documento no mesmo formato que o SELECT antigo devolvia."""
        p = {campo: de_bson(valor) for campo, valor in doc.items()}
        categoria, principal, fotos = p.pop("categoria"), p.pop("principal"), p.pop("fotos", [])
        p.pop("_id")
        p.pop("historico_preco", None)
        p["categoria_nome"] = categoria[0]["nome"] if categoria else None
        p["principal_nome"] = principal[0]["nome"] if principal else None
        p["foto_url"] = fotos[0]["url"] if fotos else None
        p["desconto"] = p.get("desconto") or Decimal(0)
        if p.get("preco_venda") is not None:
            p["preco_com_desconto"] = (p["preco_venda"] * (1 - p["desconto"] / 100)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
        return p

    def listar(self, id_categoria, busca):
        """Produtos ativos. Escolher uma categoria raiz inclui as subcategorias dela."""
        filtro = {"ativo": True}
        if id_categoria is not None:
            filhas = self.colecao.database["categorias"].find({"id_categoria_pai": id_categoria})
            filtro["id_categoria"] = {"$in": [id_categoria] + [c["id_categoria"] for c in filhas]}
        if busca:
            filtro["nome"] = {"$regex": re.escape(busca), "$options": "i"}    
        return self._consultar(filtro)

    def buscar(self, sku):
        """Busca qualquer produto, ativo ou não."""
        produtos = self._consultar({"sku": sku})
        return produtos[0] if produtos else None

    def listar_variacoes(self, sku_principal):
        return self._consultar({"sku_produto_principal": sku_principal, "ativo": True})

    def listar_principais(self):
        """Produtos que podem ter variações (os que não são variação de outro)."""
        docs = self.colecao.find({"sku_produto_principal": None, "ativo": True}, {"_id": 0, "sku": 1, "nome": 1})
        return sorted(docs, key=lambda d: d["nome"])

    def historico_de_preco(self, sku):
        doc = self.colecao.find_one({"sku": sku}, {"_id": 0, "historico_preco": 1}) or {}
        historico = [{"data_vigencia": h["data_vigencia"].date(), "preco": de_bson(h["preco"])}
                     for h in doc.get("historico_preco", [])]
        return sorted(historico, key=lambda h: h["data_vigencia"], reverse=True)

    def tem_variacoes(self, sku, apenas_ativas):
        filtro = {"sku_produto_principal": sku}
        if apenas_ativas:
            filtro["ativo"] = True
        return self.colecao.count_documents(filtro, limit=1) > 0

    def inserir(self, d):
        """C: devolve o SKU gerado. Grava também o 1º preço no histórico (antigo gatilho 05)."""
        sku = proximo_id("sku")
        documento = {"sku": sku, **{campo: para_bson(d[campo]) for campo in CAMPOS_PRODUTO},
                     "ativo": True, "fotos": [], "historico_preco": []}
        documento["historico_preco"] = [self._ponto_historico(d["preco_venda"])]
        self.colecao.insert_one(documento)
        return sku

    def atualizar(self, sku, d):
        """U: se o preço de venda mudar, grava o novo preço no histórico (antigo gatilho 05)."""
        atual = self.colecao.find_one({"sku": sku}, {"preco_venda": 1})
        mudou_preco = atual is None or de_bson(atual["preco_venda"]) != d["preco_venda"]
        alteracoes = {"$set": {campo: para_bson(d[campo]) for campo in CAMPOS_PRODUTO}}
        if mudou_preco:
            hoje = self._ponto_historico(d["preco_venda"])
            trocou = self.colecao.update_one(
                {"sku": sku, "historico_preco.data_vigencia": hoje["data_vigencia"]},
                {"$set": {"historico_preco.$.preco": hoje["preco"]}})
            if trocou.matched_count == 0:
                alteracoes["$push"] = {"historico_preco": hoje}
        self.colecao.update_one({"sku": sku}, alteracoes)

    @staticmethod
    def _ponto_historico(preco):
        return {"data_vigencia": para_bson(date.today()), "preco": para_bson(preco)}

    def desativar(self, sku):
        """D: exclusão lógica. O produto continua no banco (pedidos antigos dependem dele), só fica inativo."""
        self.colecao.update_one({"sku": sku}, {"$set": {"ativo": False}})


# ------------------------------------------------------------------ Cliente
CAMPOS_CLIENTE = ["nome", "cpf", "data_nascim", "sexo", "email"]
SEM_SENHA_E_ENDERECOS = {"_id": 0, "senha": 0, "enderecos": 0}    

def criptografar(senha):
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


class ClienteRepository(Repositorio):
    nome_colecao = "clientes"

    @staticmethod
    def _formatar(cliente):
        """O Mongo guarda data como datetime; o resto do sistema espera date."""
        if cliente:
            cliente["data_nascim"] = cliente["data_nascim"].date()
            cliente["data_cadastro"] = cliente["data_cadastro"].date()
        return cliente

    # R (Read)   
    def listar(self, busca):
        """Clientes ativos, com busca opcional por nome, e-mail ou CPF."""
        filtro = {"ativo": True}
        if busca:
            trecho = {"$regex": re.escape(busca), "$options": "i"}
            filtro["$or"] = [{"nome": trecho}, {"email": trecho}, {"cpf": trecho}]
        clientes = [self._formatar(c) for c in self.colecao.find(filtro, SEM_SENHA_E_ENDERECOS)]
        return sorted(clientes, key=lambda c: c["nome"].lower())

    # R (Read)  
    def buscar(self, id_cliente):
        return self._formatar(self.colecao.find_one({"id_cliente": id_cliente}, SEM_SENHA_E_ENDERECOS))

    # R (Read) 
    def cpf_ja_usado(self, cpf, id_do_proprio=0):
        """O CPF pertence a outro cliente? (na edição, o próprio cliente não conta)"""
        return self.colecao.count_documents({"cpf": cpf, "id_cliente": {"$ne": id_do_proprio}}, limit=1) > 0

    # R (Read)  
    def tem_pedidos_em_andamento(self, id_cliente):
        """Pedido ainda não entregue nem cancelado (o cliente é identificado pelo endereço de entrega)."""
        return conectar().pedidos.count_documents(
            {"id_cliente_entrega": id_cliente, "status": {"$nin": ["entregue", "cancelado"]}}, limit=1) > 0

    # C (Create) 
    def inserir(self, d):
        """C: devolve o id gerado. A senha é guardada já criptografada."""
        id_cliente = proximo_id("id_cliente")
        self.colecao.insert_one({
            "id_cliente": id_cliente,
            **{campo: para_bson(d[campo]) for campo in CAMPOS_CLIENTE},
            "senha": criptografar(d["senha"]),
            "data_cadastro": para_bson(date.today()),
            "ativo": True,
            "enderecos": []})
        return id_cliente

    # U (Update)
    def atualizar(self, id_cliente, d):
        """U: com senha nula, mantém a senha atual; preenchida, criptografa a nova."""
        novos_valores = {campo: para_bson(d[campo]) for campo in CAMPOS_CLIENTE}
        if d["senha"] is not None:
            novos_valores["senha"] = criptografar(d["senha"])
        self.colecao.update_one({"id_cliente": id_cliente}, {"$set": novos_valores})

    # D (Delete) 
    def desativar(self, id_cliente):
        """D: exclusão lógica (o histórico de pedidos continua apontando para o cliente)."""
        self.colecao.update_one({"id_cliente": id_cliente}, {"$set": {"ativo": False}})


# ------------------------------------------------------------------ Endereço
CAMPOS_ENDERECO = ["tipo", "logradouro", "numero", "bairro", "complemento", "cidade", "estado", "cep"]


class EnderecoRepository(Repositorio):
    nome_colecao = "clientes"

    # R (Read)  
    def listar_do_cliente(self, id_cliente):
        cliente = self.colecao.find_one({"id_cliente": id_cliente}, {"_id": 0, "enderecos": 1}) or {}
        return [{**e, "id_cliente": id_cliente} for e in cliente.get("enderecos", [])]

    # R (Read)  
    def buscar(self, id_cliente, id_endereco):
        for endereco in self.listar_do_cliente(id_cliente):
            if endereco["id_endereco"] == id_endereco:
                return endereco
        return None

    # R (Read)   
    def em_uso(self, id_cliente, id_endereco):
        """Algum pedido já usou este endereço como endereço de entrega?"""
        return conectar().pedidos.count_documents(
            {"id_cliente_entrega": id_cliente, "id_endereco_entrega": id_endereco}, limit=1) > 0

    # C (Create) 
    def inserir(self, id_cliente, d):
        """C: devolve o id_endereco gerado."""
        id_endereco = proximo_id("id_endereco")
        endereco = {"id_endereco": id_endereco, **{campo: d[campo] for campo in CAMPOS_ENDERECO}}
        self.colecao.update_one({"id_cliente": id_cliente}, {"$push": {"enderecos": endereco}})
        return id_endereco

    # U (Update) 
    def atualizar(self, id_cliente, id_endereco, d):
        # "enderecos.$" aponta para o elemento da lista que casou com o filtro
        novos_valores = {f"enderecos.$.{campo}": d[campo] for campo in CAMPOS_ENDERECO}
        self.colecao.update_one({"id_cliente": id_cliente, "enderecos.id_endereco": id_endereco},
                                {"$set": novos_valores})

    # D (Delete) 
    def excluir(self, id_cliente, id_endereco):
        """D: remove o endereço da lista (o service confere antes que nenhum pedido usa o endereço)."""
        self.colecao.update_one({"id_cliente": id_cliente}, {"$pull": {"enderecos": {"id_endereco": id_endereco}}})


# ------------------------------------------------------------------ Cupom

class CupomRepository(Repositorio):
    nome_colecao = "cupons"

    # R (Read)   
    def buscar_por_codigo(self, codigo):
        """Busca ignorando maiúsculas/minúsculas (o antigo LOWER(codigo) = LOWER(%s))."""
        filtro = {"codigo": {"$regex": f"^{re.escape(codigo)}$", "$options": "i"}}
        cupom = de_bson(self.colecao.find_one(filtro, {"_id": 0}))
        if cupom:
            cupom["validade"] = cupom["validade"].date()
        return cupom



# ------------------------------------------------------------------ Pedido
class PedidoRepository(Repositorio):
    nome_colecao = "pedidos"

    # R (Read)   
    def listar(self, status):
        filtro = {"status": status} if status else {}
        campos = {"_id": 0, "id_pedido": 1, "numero": 1, "data_hora": 1, "status": 1, "total": 1,
                  "id_cliente_entrega": 1}
        pedidos = de_bson(list(self.colecao.find(filtro, campos).sort("id_pedido", -1)))
        # substitui o JOIN com Cliente: busca de uma vez os nomes dos clientes desses pedidos
        ids = [p["id_cliente_entrega"] for p in pedidos]
        nomes = {c["id_cliente"]: c["nome"]
                 for c in conectar().clientes.find({"id_cliente": {"$in": ids}}, {"id_cliente": 1, "nome": 1})}
        for p in pedidos:
            p["cliente_nome"] = nomes[p.pop("id_cliente_entrega")]
        return pedidos

    # R (Read)  
    def buscar(self, id_pedido):
        """O pedido com o nome do cliente, o endereço de entrega e o código do cupom."""
        pedido = self.colecao.find_one({"id_pedido": id_pedido}, {"_id": 0, "itens": 0, "pagamento": 0, "eventos": 0})
        if pedido is None:
            return None
        pedido = de_bson(pedido)
        cliente = conectar().clientes.find_one({"id_cliente": pedido["id_cliente_entrega"]})
        endereco = next(e for e in cliente["enderecos"] if e["id_endereco"] == pedido["id_endereco_entrega"])
        cupom = conectar().cupons.find_one({"id_cupom": pedido["id_cupom"]})   # None se o pedido não usou cupom
        pedido.update(
            id_cliente=pedido["id_cliente_entrega"], cliente_nome=cliente["nome"],
            cupom_codigo=cupom["codigo"] if cupom else None,
            endereco_tipo=endereco["tipo"], logradouro=endereco["logradouro"], endereco_numero=endereco["numero"],
            bairro=endereco["bairro"], cidade=endereco["cidade"], estado=endereco["estado"], cep=endereco["cep"])
        return pedido

    # R (Read)   
    def listar_itens(self, id_pedido):
        """Itens do pedido, com o preço unitário que valia no dia da compra."""
        pedido = self.colecao.find_one({"id_pedido": id_pedido}, {"_id": 0, "itens": 1})
        return sorted(de_bson(pedido["itens"]), key=lambda item: item["sku"])

    # R (Read)   
    def buscar_pagamento(self, id_pedido):
        pedido = self.colecao.find_one({"id_pedido": id_pedido}, {"_id": 0, "pagamento": 1})
        return de_bson(pedido["pagamento"])

    # R (Read)   
    def listar_eventos(self, id_pedido):
        pedido = self.colecao.find_one({"id_pedido": id_pedido}, {"_id": 0, "eventos": 1})
        return pedido["eventos"]

    # C (Create) 
    def criar(self, pedido):
        """C: grava o pedido (com itens e pagamento dentro dele), baixa o estoque e conta o uso do cupom.
        """
        documento = {"id_pedido": proximo_id("id_pedido"), "numero": 1000 + proximo_id("numero_pedido"),
                     "data_hora": datetime.now(), "status": "aguardando_pagamento", **pedido, "eventos": []}
        self.colecao.insert_one(para_bson(documento))
        for item in pedido["itens"]:
            conectar().produtos.update_one({"sku": item["sku"]}, {"$inc": {"qtde_estoque": -item["quantidade"]}})
        if pedido["id_cupom"] is not None:
            conectar().cupons.update_one({"id_cupom": pedido["id_cupom"]}, {"$inc": {"qtd_usadas": 1}})
        return documento["id_pedido"]

    # U (Update)
    def atualizar_status(self, id_pedido, status):
        """U (ou D lógico, quando o status é 'cancelado'). O service garante que o status não retrocede (gatilho 09)."""
        # O filtro "status diferente de cancelado" faz o cancelamento valer uma vez só:
        # um pedido já cancelado não é encontrado, então o estoque nunca é devolvido duas vezes.
        pedido = self.colecao.find_one_and_update(
            {"id_pedido": id_pedido, "status": {"$ne": "cancelado"}}, {"$set": {"status": status}})
        if pedido and status == "cancelado":          # antigo gatilho 04: devolve o estoque e o uso do cupom
            for item in pedido["itens"]:
                conectar().produtos.update_one({"sku": item["sku"]}, {"$inc": {"qtde_estoque": item["quantidade"]}})
            if pedido["id_cupom"] is not None:
                conectar().cupons.update_one({"id_cupom": pedido["id_cupom"]}, {"$inc": {"qtd_usadas": -1}})

    # U (Update) 
    def registrar_evento(self, id_pedido, tipo_evento):
        """Evento de rastreio. Se for 'entregue', muda também o status do pedido (antigo gatilho 06)."""
        alteracoes = {"$push": {"eventos": {"tipo_evento": tipo_evento, "data_hora": datetime.now()}}}
        if tipo_evento.lower() == "entregue":
            alteracoes["$set"] = {"status": "entregue"}
        self.colecao.update_one({"id_pedido": id_pedido}, alteracoes)