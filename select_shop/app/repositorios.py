"""CAMADA DE PERSISTÊNCIA

Cada classe cuida de uma tabela e devolve os dados como dicionários
(ex.: {"sku": 3, "nome": "Tênis", ...}). Não tem regra de negócio: só lê e grava.
"""
import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()  # lê o arquivo .env 


def conectar():
    """Abre uma conexão com o PostgreSQL. Cada linha lida do banco vem como um dicionário."""
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "ecommerce"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        connect_timeout=5,
        row_factory=dict_row,
    )


class Repositorio:
    """Base com as três operações que todos os repositórios usam."""

    def consultar(self, sql, parametros=()):
        """SELECT que devolve uma lista de linhas."""
        with conectar() as conexao:          # ao sair do 'with', grava (commit) e fecha a conexão
            return conexao.execute(sql, parametros).fetchall()

    def consultar_um(self, sql, parametros=()):
        """SELECT que devolve só a primeira linha (ou None se não houver)."""
        with conectar() as conexao:
            return conexao.execute(sql, parametros).fetchone()

    def executar(self, sql, parametros=()):
        """INSERT, UPDATE ou DELETE. Se tiver RETURNING, devolve a linha resultante."""
        with conectar() as conexao:
            cursor = conexao.execute(sql, parametros)
            return cursor.fetchone() if cursor.description else None


# ------------------------------------------------------------------ Categoria
class CategoriaRepository(Repositorio):
    def listar(self):
        """Categorias raiz seguidas das suas subcategorias."""
        return self.consultar("""
            SELECT c.id_categoria, c.nome, c.id_categoria_pai, p.nome AS nome_pai
            FROM Categoria c
            LEFT JOIN Categoria p ON p.id_categoria = c.id_categoria_pai
            ORDER BY COALESCE(p.nome, c.nome), (p.id_categoria IS NOT NULL), c.nome
        """)


# ------------------------------------------------------------------ Produto
SELECT_PRODUTO = """
    SELECT p.sku, p.nome, p.descricao, p.marca, p.peso, p.altura, p.largura, p.profundidade,
           p.preco_custo, p.preco_venda, COALESCE(p.desconto, 0) AS desconto,
           ROUND(p.preco_venda * (1 - COALESCE(p.desconto, 0) / 100), 2) AS preco_com_desconto,
           p.qtde_estoque, p.tamanho, p.cor, p.id_categoria, c.nome AS categoria_nome,
           p.sku_produto_principal, pp.nome AS principal_nome, p.ativo,
           (SELECT url FROM Foto WHERE sku = p.sku ORDER BY id_foto LIMIT 1) AS foto_url
    FROM Produto p
    JOIN Categoria c ON c.id_categoria = p.id_categoria
    LEFT JOIN Produto pp ON pp.sku = p.sku_produto_principal
"""


class ProdutoRepository(Repositorio):
    def listar(self, id_categoria, busca):
        """Produtos ativos. Escolher uma categoria raiz inclui as subcategorias dela."""
        sql = SELECT_PRODUTO + " WHERE p.ativo = TRUE"
        parametros = []
        if id_categoria is not None:
            sql += " AND (p.id_categoria = %s OR c.id_categoria_pai = %s)"
            parametros += [id_categoria, id_categoria]
        if busca:
            sql += " AND LOWER(p.nome) LIKE %s"
            parametros.append(f"%{busca}%")
        return self.consultar(sql + " ORDER BY p.sku", parametros)

    def buscar(self, sku):
        """Busca qualquer produto, ativo ou não."""
        return self.consultar_um(SELECT_PRODUTO + " WHERE p.sku = %s", (sku,))

    def listar_variacoes(self, sku_principal):
        return self.consultar(SELECT_PRODUTO + " WHERE p.sku_produto_principal = %s AND p.ativo ORDER BY p.sku",
                              (sku_principal,))

    def listar_principais(self):
        """Produtos que podem ter variações (os que não são variação de outro)."""
        return self.consultar(
            "SELECT sku, nome FROM Produto WHERE sku_produto_principal IS NULL AND ativo ORDER BY nome")

    def historico_de_preco(self, sku):
        return self.consultar(
            "SELECT data_vigencia, preco FROM Historico_Preco WHERE sku = %s ORDER BY data_vigencia DESC", (sku,))

    def tem_variacoes(self, sku, apenas_ativas):
        sql = "SELECT EXISTS (SELECT 1 FROM Produto WHERE sku_produto_principal = %s"
        sql += " AND ativo) AS existe" if apenas_ativas else ") AS existe"
        return self.consultar_um(sql, (sku,))["existe"]

    def inserir(self, d):
        """C: devolve o SKU gerado. Os gatilhos do banco (05 e 07) rodam aqui."""
        linha = self.executar("""
            INSERT INTO Produto (nome, descricao, marca, peso, altura, largura, profundidade,
                                 preco_custo, preco_venda, desconto, qtde_estoque, tamanho, cor,
                                 id_categoria, sku_produto_principal)
            VALUES (%(nome)s, %(descricao)s, %(marca)s, %(peso)s, %(altura)s, %(largura)s, %(profundidade)s,
                    %(preco_custo)s, %(preco_venda)s, %(desconto)s, %(qtde_estoque)s, %(tamanho)s, %(cor)s,
                    %(id_categoria)s, %(sku_produto_principal)s)
            RETURNING sku
        """, d)
        return linha["sku"]

    def atualizar(self, sku, d):
        """U: se o preço de venda mudar, o gatilho 05 grava o novo preço no histórico."""
        self.executar("""
            UPDATE Produto
            SET nome = %(nome)s, descricao = %(descricao)s, marca = %(marca)s, peso = %(peso)s,
                altura = %(altura)s, largura = %(largura)s, profundidade = %(profundidade)s,
                preco_custo = %(preco_custo)s, preco_venda = %(preco_venda)s, desconto = %(desconto)s,
                qtde_estoque = %(qtde_estoque)s, tamanho = %(tamanho)s, cor = %(cor)s,
                id_categoria = %(id_categoria)s, sku_produto_principal = %(sku_produto_principal)s
            WHERE sku = %(sku)s
        """, {**d, "sku": sku})

    def desativar(self, sku):
        """D: exclusão lógica. O produto continua no banco (pedidos antigos dependem dele), só fica inativo."""
        self.executar("UPDATE Produto SET ativo = FALSE WHERE sku = %s", (sku,))


# ------------------------------------------------------------------ Cliente
SELECT_CLIENTE = "SELECT id_cliente, nome, cpf, data_nascim, sexo, email, data_cadastro, ativo FROM Cliente"


class ClienteRepository(Repositorio):
    def listar(self, busca):
        """Clientes ativos, com busca opcional por nome, e-mail ou CPF."""
        sql = SELECT_CLIENTE + " WHERE ativo = TRUE"
        parametros = []
        if busca:
            sql += " AND (LOWER(nome) LIKE %s OR LOWER(email) LIKE %s OR cpf LIKE %s)"
            parametros += [f"%{busca}%", f"%{busca}%", f"%{busca}%"]
        return self.consultar(sql + " ORDER BY nome", parametros)

    def buscar(self, id_cliente):
        return self.consultar_um(SELECT_CLIENTE + " WHERE id_cliente = %s", (id_cliente,))

    def cpf_ja_usado(self, cpf, id_do_proprio=0):
        """O CPF pertence a outro cliente? (na edição, o próprio cliente não conta)"""
        return self.consultar_um(
            "SELECT EXISTS (SELECT 1 FROM Cliente WHERE cpf = %s AND id_cliente <> %s) AS existe",
            (cpf, id_do_proprio))["existe"]

    def tem_pedidos_em_andamento(self, id_cliente):
        """Pedido ainda não entregue nem cancelado (o cliente é identificado pelo endereço de entrega)."""
        return self.consultar_um("""
            SELECT EXISTS (SELECT 1 FROM Pedido
                           WHERE id_cliente_entrega = %s AND status NOT IN ('entregue', 'cancelado')) AS existe
        """, (id_cliente,))["existe"]

    def inserir(self, d):
        """C: a senha é criptografada pelo próprio PostgreSQL (função crypt, bcrypt)."""
        linha = self.executar("""
            INSERT INTO Cliente (nome, cpf, data_nascim, sexo, email, senha, data_cadastro)
            VALUES (%(nome)s, %(cpf)s, %(data_nascim)s, %(sexo)s, %(email)s,
                    crypt(%(senha)s, gen_salt('bf')), CURRENT_DATE)
            RETURNING id_cliente
        """, d)
        return linha["id_cliente"]

    def atualizar(self, id_cliente, d):
        """U: com senha nula, mantém a senha atual; preenchida, criptografa a nova."""
        self.executar("""
            UPDATE Cliente
            SET nome = %(nome)s, cpf = %(cpf)s, data_nascim = %(data_nascim)s, sexo = %(sexo)s, email = %(email)s,
                senha = CASE WHEN %(senha)s::text IS NULL THEN senha
                             ELSE crypt(%(senha)s::text, gen_salt('bf')) END
            WHERE id_cliente = %(id_cliente)s
        """, {**d, "id_cliente": id_cliente})

    def desativar(self, id_cliente):
        """D: exclusão lógica (o histórico de pedidos continua apontando para o cliente)."""
        self.executar("UPDATE Cliente SET ativo = FALSE WHERE id_cliente = %s", (id_cliente,))


# ------------------------------------------------------------------ Endereço
SELECT_ENDERECO = """
    SELECT id_endereco, id_cliente, tipo, logradouro, numero, bairro, complemento, cidade, estado, cep
    FROM Endereco
"""


def _cep_com_zeros(linha):
    """No banco o CEP é um número (INTEGER); aqui ele volta a ter 8 dígitos (ex.: 01310100)."""
    if linha:
        linha["cep"] = f"{linha['cep']:08d}"
    return linha


class EnderecoRepository(Repositorio):
    """Endereço é entidade fraca: a chave é o par (id_cliente, id_endereco)."""

    def listar_do_cliente(self, id_cliente):
        linhas = self.consultar(SELECT_ENDERECO + " WHERE id_cliente = %s ORDER BY id_endereco", (id_cliente,))
        return [_cep_com_zeros(linha) for linha in linhas]

    def buscar(self, id_cliente, id_endereco):
        return _cep_com_zeros(self.consultar_um(
            SELECT_ENDERECO + " WHERE id_cliente = %s AND id_endereco = %s", (id_cliente, id_endereco)))

    def em_uso(self, id_cliente, id_endereco):
        """Algum pedido já usou este endereço como endereço de entrega?"""
        return self.consultar_um("""
            SELECT EXISTS (SELECT 1 FROM Pedido
                           WHERE id_cliente_entrega = %s AND id_endereco_entrega = %s) AS existe
        """, (id_cliente, id_endereco))["existe"]

    def inserir(self, id_cliente, d):
        """C: o id_endereco é gerado pelo banco (SERIAL)."""
        linha = self.executar("""
            INSERT INTO Endereco (id_cliente, tipo, logradouro, numero, bairro, complemento, cidade, estado, cep)
            VALUES (%(id_cliente)s, %(tipo)s, %(logradouro)s, %(numero)s, %(bairro)s, %(complemento)s,
                    %(cidade)s, %(estado)s, %(cep)s)
            RETURNING id_endereco
        """, {**d, "id_cliente": id_cliente, "cep": int(d["cep"])})
        return linha["id_endereco"]

    def atualizar(self, id_cliente, id_endereco, d):
        self.executar("""
            UPDATE Endereco
            SET tipo = %(tipo)s, logradouro = %(logradouro)s, numero = %(numero)s, bairro = %(bairro)s,
                complemento = %(complemento)s, cidade = %(cidade)s, estado = %(estado)s, cep = %(cep)s
            WHERE id_cliente = %(id_cliente)s AND id_endereco = %(id_endereco)s
        """, {**d, "id_cliente": id_cliente, "id_endereco": id_endereco, "cep": int(d["cep"])})

    def excluir(self, id_cliente, id_endereco):
        """D: exclusão física (o service confere antes que nenhum pedido usa o endereço)."""
        self.executar("DELETE FROM Endereco WHERE id_cliente = %s AND id_endereco = %s", (id_cliente, id_endereco))


# ------------------------------------------------------------------ Cupom
class CupomRepository(Repositorio):
    def buscar_por_codigo(self, codigo):
        return self.consultar_um("SELECT id_cupom, codigo FROM Cupom WHERE LOWER(codigo) = LOWER(%s)", (codigo,))


# ------------------------------------------------------------------ Pedido
class PedidoRepository(Repositorio):
    def listar(self, status):
        sql = """
            SELECT p.id_pedido, p.numero, p.data_hora, p.status, p.total, c.nome AS cliente_nome
            FROM Pedido p
            JOIN Cliente c ON c.id_cliente = p.id_cliente_entrega
        """
        parametros = []
        if status:
            sql += " WHERE p.status = %s"
            parametros.append(status)
        return self.consultar(sql + " ORDER BY p.id_pedido DESC", parametros)

    def buscar(self, id_pedido):
        """O pedido com o nome do cliente, o endereço de entrega e o código do cupom."""
        linha = self.consultar_um("""
            SELECT p.id_pedido, p.numero, p.data_hora, p.status, p.subtotal, p.frete, p.desconto, p.total,
                   p.id_cliente_entrega AS id_cliente, c.nome AS cliente_nome, cu.codigo AS cupom_codigo,
                   e.tipo AS endereco_tipo, e.logradouro, e.numero AS endereco_numero, e.bairro,
                   e.cidade, e.estado, e.cep
            FROM Pedido p
            JOIN Cliente c ON c.id_cliente = p.id_cliente_entrega
            JOIN Endereco e ON e.id_cliente = p.id_cliente_entrega AND e.id_endereco = p.id_endereco_entrega
            LEFT JOIN Cupom cu ON cu.id_cupom = p.id_cupom
            WHERE p.id_pedido = %s
        """, (id_pedido,))
        if linha:
            linha["cep"] = f"{linha['cep']:08d}"
        return linha

    def listar_itens(self, id_pedido):
        """Itens do pedido, com o preço unitário já com o desconto do produto."""
        return self.consultar("""
            SELECT ip.sku, pr.nome, pr.cor, pr.tamanho, ip.quantidade,
                   ROUND(pr.preco_venda * (1 - COALESCE(pr.desconto, 0) / 100), 2) AS preco_unitario
            FROM Item_Pedido ip
            JOIN Produto pr ON pr.sku = ip.sku
            WHERE ip.id_pedido = %s
            ORDER BY ip.sku
        """, (id_pedido,))

    def buscar_pagamento(self, id_pedido):
        return self.consultar_um(
            "SELECT tipo, dados_especif, num_parcelas, valor_parcelas FROM Pagamento WHERE id_pedido = %s",
            (id_pedido,))

    def listar_eventos(self, id_pedido):
        return self.consultar(
            "SELECT tipo_evento, data_hora FROM Evento_Entrega WHERE id_pedido = %s ORDER BY data_hora, id_evento",
            (id_pedido,))

    def criar(self, id_cliente, id_endereco, id_cupom, frete, itens, forma_pagamento, parcelas, dados_pagamento):
        """C: grava pedido, itens e pagamento numa só transação: se qualquer passo falhar, nada é gravado.

        Os gatilhos do banco trabalham aqui: 02 valida o cupom, 03 confere e baixa o estoque
        e 08 calcula subtotal, desconto e total do pedido.
        """
        with conectar() as conexao:
            id_pedido = conexao.execute("""
                INSERT INTO Pedido (numero, data_hora, status, subtotal, frete, total, desconto,
                                    id_cliente_entrega, id_endereco_entrega, id_cupom)
                VALUES ((SELECT COALESCE(MAX(numero), 1000) + 1 FROM Pedido), NOW(), 'aguardando_pagamento',
                        0, %s, %s, 0, %s, %s, %s)
                RETURNING id_pedido
            """, (frete, frete, id_cliente, id_endereco, id_cupom)).fetchone()["id_pedido"]

            for sku, quantidade in itens:
                conexao.execute("INSERT INTO Item_Pedido (id_pedido, sku, quantidade) VALUES (%s, %s, %s)",
                                (id_pedido, sku, quantidade))

            # o valor de cada parcela usa o total que o gatilho 08 acabou de calcular
            conexao.execute("""
                INSERT INTO Pagamento (id_pedido, tipo, dados_especif, num_parcelas, valor_parcelas)
                SELECT id_pedido, %s, %s, %s::int,
                       CASE WHEN %s::int IS NULL THEN NULL ELSE ROUND(total / %s::int, 2) END
                FROM Pedido WHERE id_pedido = %s
            """, (forma_pagamento, dados_pagamento, parcelas, parcelas, parcelas, id_pedido))
            return id_pedido

    def atualizar_status(self, id_pedido, status):
        """U/D: o gatilho 09 impede retrocesso, o 06 reage a eventos e o 04 devolve estoque ao cancelar."""
        self.executar("UPDATE Pedido SET status = %s WHERE id_pedido = %s", (status, id_pedido))

    def registrar_evento(self, id_pedido, tipo_evento):
        """Evento de rastreio. Se for 'entregue', o gatilho 06 muda o status do pedido."""
        self.executar("INSERT INTO Evento_Entrega (id_pedido, tipo_evento, data_hora) VALUES (%s, %s, NOW())",
                      (id_pedido, tipo_evento))
