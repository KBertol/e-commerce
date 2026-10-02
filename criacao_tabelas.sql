CREATE TABLE Categoria(
	id_categoria SERIAL PRIMARY KEY,
	nome VARCHAR(100),
	id_categoria_pai INT REFERENCES Categoria ON DELETE SET NULL
);

CREATE TABLE Produto(
	sku SERIAL PRIMARY KEY,
	nome VARCHAR(100),
	descricao VARCHAR(100),
	marca VARCHAR(50),
	peso NUMERIC,
	altura NUMERIC,
	largura NUMERIC,
	profundidade NUMERIC,
	preco_custo NUMERIC,
	preco_venda NUMERIC,
	desconto NUMERIC,
	qtde_estoque INTEGER,
	tamanho VARCHAR(20),
	cor varchar(50),
	id_categoria INT NOT NULL REFERENCES Categoria,
	sku_produto_principal INT REFERENCES Produto 
);

CREATE TABLE Foto(
	id_foto SERIAL,
	url VARCHAR(300) NOT NULL,
	descricao VARCHAR(100),
	sku INT NOT NULL REFERENCES Produto ON DELETE CASCADE,
	PRIMARY KEY (sku, id_foto)
);

CREATE TABLE Historico_Preco(
	data_vigencia DATE,
	sku INT NOT NULL REFERENCES Produto ON DELETE CASCADE,
	preco NUMERIC,
	PRIMARY KEY(data_vigencia, sku)
);

CREATE TABLE Cliente(
	id_cliente SERIAL PRIMARY KEY,
	nome VARCHAR(100),
	cpf VARCHAR(15),
	data_nascim DATE,
	sexo VARCHAR(20),
	email VARCHAR(50),
	senha VARCHAR(200),
	data_cadastro DATE
);

CREATE TABLE Endereco(
	id_endereco SERIAL,
	id_cliente INT NOT NULL REFERENCES Cliente ON DELETE CASCADE,
	tipo VARCHAR(50),
	logradouro VARCHAR(50),
	numero INTEGER,
	bairro VARCHAR(50),
	complemento VARCHAR(50),
	cidade VARCHAR(50),
	estado VARCHAR(50),
	cep VARCHAR(10),
	PRIMARY KEY (id_cliente, id_endereco)
);

CREATE TABLE Cupom(
	id_cupom SERIAL PRIMARY KEY,
	codigo VARCHAR(20) UNIQUE NOT NULL,
	valor NUMERIC,
	tipo_desconto VARCHAR(50),
	validade DATE,
	qtd_usadas INTEGER,
	qtd_usos_permitidos INTEGER
);

CREATE TABLE Pedido(
	id_pedido SERIAL PRIMARY KEY,
	numero INTEGER,
	data_hora TIMESTAMP,
	status VARCHAR(30), -- aguardando_pagamento → pago → em_separacao → enviado → entregue (ou 	cancelado, que pode ocorrer a qualquer momento)
	subtotal NUMERIC,
	frete NUMERIC,
	total NUMERIC,
	desconto NUMERIC,
	id_cliente_entrega INT NOT NULL,
	id_endereco_entrega INT NOT NULL,
	id_cupom INT REFERENCES Cupom ON DELETE SET NULL,
	FOREIGN KEY (id_cliente_entrega, id_endereco_entrega) 
		REFERENCES Endereco(id_cliente, id_endereco)
);

CREATE TABLE Item_Pedido(
	id_pedido INT NOT NULL REFERENCES Pedido ON DELETE CASCADE,
	sku INT NOT NULL REFERENCES Produto,
	quantidade INTEGER,
	PRIMARY KEY(id_pedido, sku)
);

CREATE TABLE Item_Carrinho(
	id_cliente INT NOT NULL REFERENCES Cliente ON DELETE CASCADE,
	sku INT NOT NULL REFERENCES Produto ON DELETE CASCADE, 
	quantidade INTEGER,
	PRIMARY KEY(id_cliente, sku)
);

CREATE TABLE Avaliacao(
	sku INT NOT NULL REFERENCES Produto, 
	id_cliente INT NOT NULL REFERENCES Cliente,
	nota NUMERIC,
	comentario VARCHAR(100),
	data DATE,
	PRIMARY KEY(sku, id_cliente)
);

CREATE TABLE Pagamento(
	id_pagamento SERIAL,
	id_pedido INT NOT NULL REFERENCES Pedido ON DELETE CASCADE,
	tipo VARCHAR(50),
	dados_especif VARCHAR(50),
	num_parcelas INTEGER,
	valor_parcelas NUMERIC,
	PRIMARY KEY(id_pagamento, id_pedido)
);

CREATE TABLE Evento_Entrega(
	id_evento SERIAL,
	id_pedido INT NOT NULL REFERENCES Pedido ON DELETE CASCADE,
	tipo_evento VARCHAR(50),
	data_hora TIMESTAMP,
	PRIMARY KEY(id_evento, id_pedido)
);


