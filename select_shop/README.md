# SELECT Shop (Python + HTML/CSS/JavaScript)

Trabalho prático de Banco de Dados II — Tema 6: Sistema de Controle de E-commerce.
Faz o CRUD (criar, consultar, atualizar e excluir) de **Produto**, **Cliente**, **Endereço** e **Pedido**,
usando o banco PostgreSQL do trabalho (tabelas, gatilhos e dados de exemplo em `banco/`).

## Estrutura

```
loja-simples/
├── app/                    servidor em Python (FastAPI)
│   ├── main.py             APRESENTAÇÃO: as rotas da API (/api/produtos, /api/clientes...)
│   ├── servicos.py         NEGÓCIO: regras e validações (classes ProdutoService, ClienteService...)
│   ├── repositorios.py     PERSISTÊNCIA: todo o SQL (classes ProdutoRepository, ClienteRepository...)
│   └── modelos.py          classes dos dados que chegam dos formulários
├── banco/                  scripts SQL: 01_ddl (tabelas), 02_gatilhos_e_funcoes, 03_povoamento
├── frontend/               o que o navegador mostra
│   ├── index.html          catálogo de produtos        ├── clientes.html     lista de clientes
│   ├── produto.html        detalhe do produto          ├── cliente.html      detalhe + endereços
│   ├── produto-form.html   cadastro/edição             ├── cliente-form.html cadastro/edição
│   ├── pedidos.html        lista de pedidos            ├── pedido.html       detalhe, status e rastreio
│   ├── pedido-form.html    novo pedido
│   ├── app.js              funções comuns (fala com a API, formata valores)
│   └── estilo.css          cores do site
├── requirements.txt        bibliotecas Python usadas
└── .env.example            modelo do arquivo com a senha do banco
```

## As três camadas

| Camada | Arquivos | O que faz |
|---|---|---|
| Apresentação | `frontend/*.html`, `app.js`, `main.py` | Telas e a "porta de entrada" da API |
| Negócio | `servicos.py` | Decide o que é permitido (ex.: preço > 0, CPF válido, não excluir cliente com pedido em andamento) |
| Persistência | `repositorios.py` | Único lugar com SQL; lê e grava no PostgreSQL |

As regras que dependem de várias tabelas (estoque, cupom, histórico de preço, variações de produto)
ficam nos **gatilhos do banco** (`banco/02_gatilhos_e_funcoes.sql`). Quando um gatilho barra algo, a mensagem
dele aparece na tela.

## Pedido

- **Criar** (`pedido-form.html`): escolhe o cliente, o endereço de entrega, os itens, a forma de pagamento
  (cartão com parcelas, PIX ou boleto) e, se quiser, um cupom.
- **Consultar**: lista com filtro por status; detalhe com itens, valores, pagamento, endereço e rastreio.
- **Atualizar**: "Marcar como..." avança o status (aguardando pagamento → pago → em separação → enviado → entregue)
  e, com o pedido enviado, registra eventos de rastreio. O evento "Entregue" muda o status sozinho.
- **Excluir = cancelar**: o pedido fica com status "cancelado" (não é apagado).

Regras no `servicos.py` (`PedidoService`): cliente e endereço válidos, pelo menos um item, sem produto repetido,
cupom existente, forma de pagamento válida e **frete = R$ 12,00 + R$ 3,00 por kg do pedido** (regra simplificada).

O pedido, os itens e o pagamento são gravados em **uma única transação**: se qualquer passo falhar (por exemplo,
estoque insuficiente), nada é gravado. Quem faz o resto são os gatilhos do banco:

| Gatilho | O que faz no pedido |
|---|---|
| 02 | valida o cupom (validade e limite de usos) e conta o uso |
| 03 | confere o estoque e baixa a quantidade de cada item |
| 08 | calcula subtotal (com o desconto do produto), desconto do cupom e total |
| 09 | impede o status de voltar para trás |
| 06 | o evento "Entregue" marca o pedido como entregue |
| 04 | ao cancelar, devolve o estoque e o uso do cupom |

## O caminho de um clique (exemplo: botão "Excluir" de um produto)

1. `index.html`: o botão chama a função `excluir(sku)` (JavaScript).
2. `app.js`: `api()` usa `fetch` para enviar `DELETE /api/produtos/5` ao servidor.
3. `main.py`: a rota `excluir_produto` recebe o pedido e chama o service.
4. `servicos.py`: `ProdutoService.excluir` confere as regras (ex.: o produto tem variações ativas?).
5. `repositorios.py`: `ProdutoRepository.desativar` executa o `UPDATE ... SET ativo = FALSE` no PostgreSQL.
6. A resposta volta pelo mesmo caminho; o JavaScript recarrega a página e mostra "Produto excluído."
   Se algo deu errado, o servidor responde com a mensagem e o JavaScript a mostra em vermelho.

Outro exemplo, **fazer um pedido**: `pedido-form.html` junta os dados do formulário e envia `POST /api/pedidos`;
`main.py` chama `PedidoService.cadastrar` (valida tudo e calcula o frete); `PedidoRepository.criar` grava pedido,
itens e pagamento numa transação; os gatilhos 02, 03 e 08 conferem o cupom, baixam o estoque e calculam os totais;
se algum deles recusar, a mensagem volta e aparece em vermelho na tela.

A exclusão de produto e de cliente é **lógica** (a coluna `ativo` vira falso), porque pedidos antigos dependem
deles. A exclusão de endereço é **física** (`DELETE`), e só é permitida se nenhum pedido usou o endereço.

## Vocabulário

- **API**: o conjunto de endereços que o servidor responde (ex.: `/api/produtos`).
- **JSON**: formato de texto em que servidor e navegador trocam dados (`{"sku": 3, "nome": "Tênis"}`).
- **fetch**: comando do JavaScript que faz um pedido ao servidor.
- **FastAPI**: biblioteca Python que cria a API. **uvicorn**: o programa que roda o servidor.

## Como executar

Requisitos: Python 3.10+ e PostgreSQL (com a extensão `pgcrypto`, usada para criptografar senhas).

1. Criar o banco, na pasta do projeto (pede a senha do PostgreSQL):
   ```bash
   createdb -U postgres ecommerce
   psql -U postgres -d ecommerce -f banco/01_ddl.sql
   psql -U postgres -d ecommerce -f banco/02_gatilhos_e_funcoes.sql
   psql -U postgres -d ecommerce -f banco/03_povoamento.sql
   ```
2. Instalar as bibliotecas e configurar a conexão:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env          # edite o .env com usuário, senha e nome do banco
   ```
3. Executar e abrir <http://localhost:8000>:
   ```bash
   uvicorn app.main:app
   ```
   A página <http://localhost:8000/docs> lista todos os endereços da API e permite testá-los.

Se não conectar ao banco, a tela mostra o motivo (senha incorreta, banco inexistente...).
