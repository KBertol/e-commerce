"""CAMADA DE NEGÓCIO: as regras do sistema.
"""
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.repositorios import (CategoriaRepository, ClienteRepository, CupomRepository, EnderecoRepository,
                              PedidoRepository, ProdutoRepository)


class RegraNegocioException(Exception):
    """Alguma regra foi violada. A mensagem é mostrada ao usuário."""


class NaoEncontradoException(Exception):
    """O registro pedido não existe."""


def limpar(texto):
    """Tira espaços das pontas; texto vazio vira None (nulo)."""
    if texto is None or not texto.strip():
        return None
    return texto.strip()


# ------------------------------------------------------------------ Categoria
class CategoriaService:
    def __init__(self):
        self.categorias = CategoriaRepository()

    def listar(self):
        return self.categorias.listar()


# ------------------------------------------------------------------ Produto
class ProdutoService:
    def __init__(self):
        self.produtos = ProdutoRepository()

    # R: consultar
    def listar(self, id_categoria, busca):
        return self.produtos.listar(id_categoria, busca.strip().lower())

    def listar_principais(self, excluir_sku):
        return [p for p in self.produtos.listar_principais() if p["sku"] != excluir_sku]

    def buscar(self, sku):
        """Devolve o produto junto com suas variações e o histórico de preços."""
        produto = self._buscar_ou_falhar(sku)
        produto["variacoes"] = self.produtos.listar_variacoes(sku)
        produto["historico"] = self.produtos.historico_de_preco(sku)
        return produto

    # C: criar
    def cadastrar(self, dados):
        self._validar(dados)
        self._validar_variacao(dados, sku=None)
        return self.produtos.inserir(dados.model_dump())

    # U: atualizar
    def atualizar(self, sku, dados):
        self._buscar_para_editar(sku)
        self._validar(dados)
        if dados.sku_produto_principal is not None and self.produtos.tem_variacoes(sku, apenas_ativas=False):
            raise RegraNegocioException(
                "Este produto já tem variações, então não pode virar variação de outro produto.")
        self._validar_variacao(dados, sku)
        self.produtos.atualizar(sku, dados.model_dump())

    # D: excluir (exclusão lógica: o produto fica inativo)
    def excluir(self, sku):
        self._buscar_para_editar(sku)
        if self.produtos.tem_variacoes(sku, apenas_ativas=True):
            raise RegraNegocioException(f"O produto {sku} tem variações ativas. Exclua as variações antes.")
        self.produtos.desativar(sku)

    # ---- apoio
    def _buscar_ou_falhar(self, sku):
        produto = self.produtos.buscar(sku)
        if produto is None:
            raise NaoEncontradoException(f"Produto {sku} não encontrado.")
        return produto

    def _buscar_para_editar(self, sku):
        produto = self._buscar_ou_falhar(sku)
        if not produto["ativo"]:
            raise RegraNegocioException(f"O produto {sku} foi excluído e não pode ser alterado.")

    def _validar(self, d):
        d.nome = limpar(d.nome)
        d.descricao = limpar(d.descricao)
        d.marca = limpar(d.marca)
        d.cor = limpar(d.cor)
        if d.desconto is None:
            d.desconto = Decimal(0)

        if d.nome is None:
            raise RegraNegocioException("Informe o nome do produto.")
        if len(d.nome) > 100:
            raise RegraNegocioException("O nome pode ter no máximo 100 caracteres.")
        if d.descricao is not None and len(d.descricao) > 100:
            raise RegraNegocioException("A descrição pode ter no máximo 100 caracteres.")
        if d.id_categoria is None:
            raise RegraNegocioException("Selecione a categoria do produto.")
        if d.preco_custo is None or d.preco_custo < 0:
            raise RegraNegocioException("Informe um preço de custo válido (zero ou maior).")
        if d.preco_venda is None or d.preco_venda <= 0:
            raise RegraNegocioException("Informe um preço de venda maior que zero.")
        if d.desconto < 0 or d.desconto > 100:
            raise RegraNegocioException("O desconto deve ficar entre 0% e 100%.")
        if d.qtde_estoque is None or d.qtde_estoque < 0:
            raise RegraNegocioException("Informe uma quantidade em estoque válida (zero ou maior).")
        if d.sku_produto_principal is not None and d.tamanho is None and d.cor is None:
            raise RegraNegocioException("Uma variação precisa ter tamanho ou cor para se diferenciar do principal.")
        
    def _validar_variacao(self, d, sku):
        """Antigo gatilho 07: variação sem ciclo/aninhamento e na mesma categoria do principal."""
        if d.sku_produto_principal is None:
            return
        if d.sku_produto_principal == sku:
            raise RegraNegocioException(f"Produto {sku} não pode ser variação de si mesmo")
        principal = self.produtos.buscar(d.sku_produto_principal)
        if principal is None:
            raise RegraNegocioException(f"Produto principal {d.sku_produto_principal} não encontrado.")
        if principal["sku_produto_principal"] is not None:
            raise RegraNegocioException(
                f"Produto {d.sku_produto_principal} já é uma variação (do produto "
                f"{principal['sku_produto_principal']}) e não pode ser principal de outra variação")
        if d.id_categoria != principal["id_categoria"]:
            raise RegraNegocioException(
                f"A variação deve pertencer a mesma categoria {principal['id_categoria']} do produto principal")

# ------------------------------------------------------------------ Cliente e Endereço
class ClienteService:
    def __init__(self):
        self.clientes = ClienteRepository()
        self.enderecos = EnderecoRepository()

    # R: consultar
    def listar(self, busca):
        return self.clientes.listar(busca.strip().lower())

    def buscar(self, id_cliente):
        """Devolve o cliente junto com seus endereços."""
        cliente = self._buscar_ou_falhar(id_cliente)
        cliente["enderecos"] = self.enderecos.listar_do_cliente(id_cliente)
        return cliente

    # C: criar
    def cadastrar(self, dados):
        self._validar(dados)
        if self.clientes.cpf_ja_usado(dados.cpf):
            raise RegraNegocioException(f"Já existe um cliente cadastrado com o CPF {dados.cpf}.")
        if dados.senha is None or len(dados.senha) < 6:
            raise RegraNegocioException("A senha deve ter pelo menos 6 caracteres.")
        return self.clientes.inserir(dados.model_dump())

    # U: atualizar (senha em branco = manter a atual)
    def atualizar(self, id_cliente, dados):
        self._buscar_para_editar(id_cliente)
        self._validar(dados)
        if self.clientes.cpf_ja_usado(dados.cpf, id_cliente):
            raise RegraNegocioException(f"Outro cliente já usa o CPF {dados.cpf}.")
        if dados.senha is not None and not dados.senha.strip():
            dados.senha = None
        if dados.senha is not None and len(dados.senha) < 6:
            raise RegraNegocioException("A nova senha deve ter pelo menos 6 caracteres.")
        self.clientes.atualizar(id_cliente, dados.model_dump())

    # D: excluir (exclusão lógica; bloqueada se houver pedido em andamento)
    def excluir(self, id_cliente):
        self._buscar_para_editar(id_cliente)
        if self.clientes.tem_pedidos_em_andamento(id_cliente):
            raise RegraNegocioException("O cliente tem pedidos em andamento e não pode ser excluído agora.")
        self.clientes.desativar(id_cliente)

    # ---- endereços
    def adicionar_endereco(self, id_cliente, dados):
        self._buscar_para_editar(id_cliente)
        self._validar_endereco(dados)
        return self.enderecos.inserir(id_cliente, dados.model_dump())

    def atualizar_endereco(self, id_cliente, id_endereco, dados):
        self._buscar_para_editar(id_cliente)
        self._buscar_endereco(id_cliente, id_endereco)
        self._validar_endereco(dados)
        self.enderecos.atualizar(id_cliente, id_endereco, dados.model_dump())

    def excluir_endereco(self, id_cliente, id_endereco):
        """Exclusão física, permitida só se nenhum pedido usou o endereço."""
        self._buscar_para_editar(id_cliente)
        self._buscar_endereco(id_cliente, id_endereco)
        if self.enderecos.em_uso(id_cliente, id_endereco):
            raise RegraNegocioException("Este endereço já foi usado em pedidos e não pode ser excluído.")
        self.enderecos.excluir(id_cliente, id_endereco)

    # ---- apoio
    def _buscar_ou_falhar(self, id_cliente):
        cliente = self.clientes.buscar(id_cliente)
        if cliente is None:
            raise NaoEncontradoException(f"Cliente {id_cliente} não encontrado.")
        return cliente

    def _buscar_para_editar(self, id_cliente):
        if not self._buscar_ou_falhar(id_cliente)["ativo"]:
            raise RegraNegocioException(f"O cliente {id_cliente} foi excluído e não pode ser alterado.")

    def _buscar_endereco(self, id_cliente, id_endereco):
        if self.enderecos.buscar(id_cliente, id_endereco) is None:
            raise NaoEncontradoException("Endereço não encontrado.")

    def _validar(self, d):
        d.nome = limpar(d.nome)
        d.email = limpar(d.email)
        d.sexo = limpar(d.sexo)

        if d.nome is None:
            raise RegraNegocioException("Informe o nome do cliente.")
        if len(d.nome) > 100:
            raise RegraNegocioException("O nome pode ter no máximo 100 caracteres.")

        digitos = re.sub(r"\D", "", d.cpf or "")          # fica só com os números
        if not self._cpf_valido(digitos):
            raise RegraNegocioException("CPF inválido.")
        d.cpf = f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"

        if d.data_nascim is None or d.data_nascim >= date.today():
            raise RegraNegocioException("Informe uma data de nascimento válida (no passado).")
        if d.email is None or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", d.email):
            raise RegraNegocioException("Informe um e-mail válido.")
        if len(d.email) > 50:
            raise RegraNegocioException("O e-mail pode ter no máximo 50 caracteres.")

    def _validar_endereco(self, e):
        e.tipo = limpar(e.tipo)
        e.logradouro = limpar(e.logradouro)
        e.bairro = limpar(e.bairro)
        e.complemento = limpar(e.complemento)
        e.cidade = limpar(e.cidade)
        e.estado = (limpar(e.estado) or "").upper()
        e.cep = re.sub(r"\D", "", e.cep or "")

        if e.tipo is None:
            raise RegraNegocioException("Informe o tipo do endereço (principal, trabalho...).")
        if e.logradouro is None or e.bairro is None or e.cidade is None:
            raise RegraNegocioException("Logradouro, bairro e cidade são obrigatórios.")
        if e.numero is None or e.numero <= 0:
            raise RegraNegocioException("Informe o número do endereço.")
        if not re.fullmatch(r"[A-Z]{2}", e.estado):
            raise RegraNegocioException("Informe o estado com 2 letras (ex.: SC).")
        if not re.fullmatch(r"\d{8}", e.cep):
            raise RegraNegocioException("O CEP deve ter 8 dígitos.")

    @staticmethod
    def _cpf_valido(cpf):
        """Confere os dois dígitos verificadores do CPF."""
        if len(cpf) != 11 or len(set(cpf)) == 1:
            return False
        for posicao in (9, 10):
            soma = sum(int(cpf[i]) * (posicao + 1 - i) for i in range(posicao))
            if (soma * 10 % 11) % 10 != int(cpf[posicao]):
                return False
        return True


# ------------------------------------------------------------------ Pedido
class PedidoService:
    ORDEM_DOS_STATUS = ["aguardando_pagamento", "pago", "em_separacao", "enviado", "entregue"]
    EVENTOS = ["saiu_para_entrega", "em_transito", "em_rota_de_entrega", "entregue"]
    FORMAS_DE_PAGAMENTO = ["cartao_credito", "pix", "boleto"]

    def __init__(self):
        self.pedidos = PedidoRepository()
        self.clientes = ClienteRepository()
        self.enderecos = EnderecoRepository()
        self.produtos = ProdutoRepository()
        self.cupons = CupomRepository()

    # R: consultar
    def listar(self, status):
        return self.pedidos.listar(status)

    def buscar(self, id_pedido):
        """Devolve o pedido com itens, pagamento, eventos de entrega e o próximo status possível."""
        pedido = self._buscar_ou_falhar(id_pedido)
        pedido["itens"] = self.pedidos.listar_itens(id_pedido)
        pedido["pagamento"] = self.pedidos.buscar_pagamento(id_pedido)
        pedido["eventos"] = self.pedidos.listar_eventos(id_pedido)
        pedido["proximo_status"] = self._proximo_status(pedido["status"])
        return pedido

    # C: criar
    def cadastrar(self, dados):
        cliente = self.clientes.buscar(dados.id_cliente) if dados.id_cliente else None
        if cliente is None or not cliente["ativo"]:
            raise RegraNegocioException("Selecione um cliente.")
        if not dados.id_endereco or self.enderecos.buscar(dados.id_cliente, dados.id_endereco) is None:
            raise RegraNegocioException("Selecione um endereço de entrega do cliente.")

        # itens: pelo menos um, sem produto repetido, todos existentes e ativos
        if not dados.itens:
            raise RegraNegocioException("Adicione pelo menos um item ao pedido.")
        itens, skus_vistos, peso_total = [], set(), Decimal(0)
        for item in dados.itens:
            if item.sku is None or item.quantidade is None or item.quantidade <= 0:
                raise RegraNegocioException("Cada item precisa de um produto e de uma quantidade maior que zero.")
            if item.sku in skus_vistos:
                raise RegraNegocioException(f"O produto {item.sku} aparece mais de uma vez. Some as quantidades.")
            skus_vistos.add(item.sku)
            produto = self.produtos.buscar(item.sku)
            if produto is None or not produto["ativo"]:
                raise RegraNegocioException(f"O produto {item.sku} não está disponível.")
            if item.quantidade > produto["qtde_estoque"]:                      # antigo gatilho 03
                raise RegraNegocioException(f"Estoque indisponível. Estoque: {produto['qtde_estoque']} produtos")
            peso_total += (produto["peso"] or Decimal(0)) * item.quantidade
            itens.append({"sku": item.sku, "nome": produto["nome"], "cor": produto["cor"],
                          "tamanho": produto["tamanho"], "quantidade": item.quantidade,
                          "preco_unitario": produto["preco_com_desconto"]})

        # cupom
        cupom = None
        codigo = limpar(dados.codigo_cupom)
        if codigo:
            cupom = self.cupons.buscar_por_codigo(codigo)
            if cupom is None:
                raise RegraNegocioException(f"Cupom {codigo} não encontrado.")
            if cupom["validade"] < date.today():
                raise RegraNegocioException(f"Cupom expirado (validade {cupom['validade']})")
            if cupom["qtd_usadas"] + 1 > cupom["qtd_usos_permitidos"]:
                raise RegraNegocioException(
                    f"Cupom usado {cupom['qtd_usadas']} vezes, limite de {cupom['qtd_usos_permitidos']} usos")

        # pagamento
        if dados.forma_pagamento not in self.FORMAS_DE_PAGAMENTO:
            raise RegraNegocioException("Escolha a forma de pagamento.")
        parcelas = None
        if dados.forma_pagamento == "cartao_credito":
            parcelas = dados.parcelas or 1
            if parcelas < 1 or parcelas > 12:
                raise RegraNegocioException("O parcelamento vai de 1 a 12 vezes.")
        detalhe = limpar(dados.dados_pagamento)
        if detalhe is not None and len(detalhe) > 50:
            raise RegraNegocioException("Os dados do pagamento podem ter no máximo 50 caracteres.")

        # frete (regra simplificada): R$ 12,00 + R$ 3,00 por kg do pedido
        frete = (Decimal(12) + Decimal(3) * peso_total).quantize(Decimal("0.01"))

        subtotal, desconto, total = self._calcular_totais(itens, frete, cupom)
        valor_parcela = (total / parcelas).quantize(Decimal("0.01"), ROUND_HALF_UP) if parcelas else None
        return self.pedidos.criar({
            "id_cliente_entrega": dados.id_cliente, "id_endereco_entrega": dados.id_endereco,
            "id_cupom": cupom["id_cupom"] if cupom else None,
            "subtotal": subtotal, "frete": frete, "desconto": desconto, "total": total, "itens": itens,
            "pagamento": {"tipo": dados.forma_pagamento, "dados_especif": detalhe,
                          "num_parcelas": parcelas, "valor_parcelas": valor_parcela}})

    @staticmethod
    def _calcular_totais(itens, frete, cupom):
        """Antigo gatilho 08: subtotal = soma dos itens; desconto vem do cupom; total = subtotal + frete - desconto."""
        subtotal = sum((i["quantidade"] * i["preco_unitario"] for i in itens), Decimal(0))
        desconto = Decimal(0)
        if cupom is not None and cupom["tipo_desconto"] == "percentual":
            desconto = (subtotal * cupom["valor"] / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        elif cupom is not None:
            desconto = cupom["valor"]
        return subtotal, desconto, subtotal + frete - desconto

    # U: avançar o status (aguardando pagamento -> pago -> em separação -> enviado -> entregue)
    def avancar(self, id_pedido):
        pedido = self._buscar_ou_falhar(id_pedido)
        proximo = self._proximo_status(pedido["status"])
        if proximo is None:
            raise RegraNegocioException("Este pedido já está finalizado.")
        self.pedidos.atualizar_status(id_pedido, proximo)

    # U: registrar um evento de rastreio da entrega
    def registrar_evento(self, id_pedido, dados):
        pedido = self._buscar_ou_falhar(id_pedido)
        if dados.tipo_evento not in self.EVENTOS:
            raise RegraNegocioException("Escolha o evento de entrega.")
        if pedido["status"] != "enviado":
            raise RegraNegocioException("Só é possível registrar entrega de pedidos que já foram enviados.")
        self.pedidos.registrar_evento(id_pedido, dados.tipo_evento)

    # D: cancelar (exclusão lógica; o repositório devolve o estoque e o uso do cupom)
    def cancelar(self, id_pedido):
        pedido = self._buscar_ou_falhar(id_pedido)
        if pedido["status"] in ("entregue", "cancelado"):
            raise RegraNegocioException("Só é possível cancelar pedidos que ainda não foram entregues.")
        self.pedidos.atualizar_status(id_pedido, "cancelado")

    # ---- apoio
    def _buscar_ou_falhar(self, id_pedido):
        pedido = self.pedidos.buscar(id_pedido)
        if pedido is None:
            raise NaoEncontradoException(f"Pedido {id_pedido} não encontrado.")
        return pedido

    def _proximo_status(self, status):
        if status not in self.ORDEM_DOS_STATUS or status == self.ORDEM_DOS_STATUS[-1]:
            return None
        return self.ORDEM_DOS_STATUS[self.ORDEM_DOS_STATUS.index(status) + 1]
