"""CAMADA DE APRESENTAÇÃO (parte Python): a API que o navegador chama.

Cada função abaixo é uma "rota": o JavaScript da página faz um pedido (fetch) para um endereço
(ex.: GET /api/produtos) e a função correspondente responde com JSON.
Esta camada só recebe o pedido, chama o service e devolve a resposta; as regras ficam em servicos.py.
"""
from pathlib import Path

import psycopg
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.modelos import ClienteEntrada, EnderecoEntrada, EventoEntrada, PedidoEntrada, ProdutoEntrada
from app.servicos import (CategoriaService, ClienteService, NaoEncontradoException, PedidoService,
                          ProdutoService, RegraNegocioException)

app = FastAPI(title="SELECT Shop - API")

categorias = CategoriaService()
produtos = ProdutoService()
clientes = ClienteService()
pedidos = PedidoService()


# ---------------------------------------------------------------- Categorias
@app.get("/api/categorias")
def listar_categorias():
    return categorias.listar()


# ---------------------------------------------------------------- Produtos
@app.get("/api/produtos")
def listar_produtos(categoria: str = "", busca: str = ""):
    return produtos.listar(int(categoria) if categoria.isdigit() else None, busca)


@app.get("/api/produtos/principais")        
def listar_principais(excluir: int = 0):
    return produtos.listar_principais(excluir)


@app.get("/api/produtos/{sku}")
def detalhar_produto(sku: int):
    return produtos.buscar(sku)


@app.post("/api/produtos", status_code=201)
def criar_produto(dados: ProdutoEntrada):
    return {"sku": produtos.cadastrar(dados)}


@app.put("/api/produtos/{sku}")
def atualizar_produto(sku: int, dados: ProdutoEntrada):
    produtos.atualizar(sku, dados)
    return {"sku": sku}


@app.delete("/api/produtos/{sku}", status_code=204)
def excluir_produto(sku: int):
    produtos.excluir(sku)
    return Response(status_code=204)


# ---------------------------------------------------------------- Clientes
@app.get("/api/clientes")
def listar_clientes(busca: str = ""):
    return clientes.listar(busca)


@app.get("/api/clientes/{id_cliente}")
def detalhar_cliente(id_cliente: int):
    return clientes.buscar(id_cliente)


@app.post("/api/clientes", status_code=201)
def criar_cliente(dados: ClienteEntrada):
    return {"id_cliente": clientes.cadastrar(dados)}


@app.put("/api/clientes/{id_cliente}")
def atualizar_cliente(id_cliente: int, dados: ClienteEntrada):
    clientes.atualizar(id_cliente, dados)
    return {"id_cliente": id_cliente}


@app.delete("/api/clientes/{id_cliente}", status_code=204)
def excluir_cliente(id_cliente: int):
    clientes.excluir(id_cliente)
    return Response(status_code=204)


# ---------------------------------------------------------------- Endereços do cliente
@app.post("/api/clientes/{id_cliente}/enderecos", status_code=201)
def criar_endereco(id_cliente: int, dados: EnderecoEntrada):
    return {"id_endereco": clientes.adicionar_endereco(id_cliente, dados)}


@app.put("/api/clientes/{id_cliente}/enderecos/{id_endereco}")
def atualizar_endereco(id_cliente: int, id_endereco: int, dados: EnderecoEntrada):
    clientes.atualizar_endereco(id_cliente, id_endereco, dados)
    return {"id_endereco": id_endereco}


@app.delete("/api/clientes/{id_cliente}/enderecos/{id_endereco}", status_code=204)
def excluir_endereco(id_cliente: int, id_endereco: int):
    clientes.excluir_endereco(id_cliente, id_endereco)
    return Response(status_code=204)


# ---------------------------------------------------------------- Pedidos
@app.get("/api/pedidos")
def listar_pedidos(status: str = ""):
    return pedidos.listar(status)


@app.get("/api/pedidos/{id_pedido}")
def detalhar_pedido(id_pedido: int):
    return pedidos.buscar(id_pedido)


@app.post("/api/pedidos", status_code=201)
def criar_pedido(dados: PedidoEntrada):
    return {"id_pedido": pedidos.cadastrar(dados)}


@app.post("/api/pedidos/{id_pedido}/avancar")
def avancar_pedido(id_pedido: int):
    pedidos.avancar(id_pedido)
    return {"id_pedido": id_pedido}


@app.post("/api/pedidos/{id_pedido}/eventos", status_code=201)
def registrar_evento(id_pedido: int, dados: EventoEntrada):
    pedidos.registrar_evento(id_pedido, dados)
    return {"id_pedido": id_pedido}


@app.delete("/api/pedidos/{id_pedido}", status_code=204)       # "excluir" um pedido = cancelar
def cancelar_pedido(id_pedido: int):
    pedidos.cancelar(id_pedido)
    return Response(status_code=204)


# ---------------------------------------------------------------- Erros -> mensagens para o navegador
@app.exception_handler(RegraNegocioException)
async def regra_violada(request: Request, erro: RegraNegocioException):
    return JSONResponse(status_code=400, content={"detail": str(erro)})


@app.exception_handler(NaoEncontradoException)
async def nao_encontrado(request: Request, erro: NaoEncontradoException):
    return JSONResponse(status_code=404, content={"detail": str(erro)})


@app.exception_handler(psycopg.OperationalError)
async def banco_indisponivel(request: Request, erro: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={
        "detail": f"Não consegui acessar o banco de dados. Confira o arquivo .env. ({str(erro).strip()})"})


@app.exception_handler(psycopg.Error)
async def erro_do_banco(request: Request, erro: psycopg.Error):
    # As mensagens dos gatilhos (RAISE EXCEPTION) chegam aqui, ex."
    return JSONResponse(status_code=400, content={"detail": erro.diag.message_primary or str(erro)})


@app.exception_handler(RequestValidationError)
async def dado_invalido(request: Request, erro: RequestValidationError):
    campo = ".".join(str(parte) for parte in erro.errors()[0]["loc"] if parte != "body")
    return JSONResponse(status_code=422, content={"detail": f"Valor inválido no campo '{campo}'."})


# O front (HTML, CSS e JavaScript) é entregue pela própria aplicação.
# Fica por último para não cobrir as rotas /api acima.
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True))
