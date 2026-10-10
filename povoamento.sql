-- POVOAMENTO DO BANCO E-COMMERCE
-- Rodar DEPOIS do DDL das tabelas e do script de gatilhos e funções.
-- A ordem respeita as FKs e dispara os gatilhos de propósito:
--   estoque (03/04), cupom (02), totais do pedido (08), status (06/09) e histórico de preço (05).

CREATE EXTENSION IF NOT EXISTS pgcrypto; -- crypt()/gen_salt() para a senha criptografada

-- 1) CATEGORIA (raízes primeiro, depois subcategorias)
INSERT INTO Categoria (id_categoria, nome, id_categoria_pai) VALUES
(1,  'Eletrônicos',      NULL),
(2,  'Moda',             NULL),
(3,  'Casa e Decoração', NULL),
(4,  'Esportes',         NULL);

INSERT INTO Categoria (id_categoria, nome, id_categoria_pai) VALUES
(5,  'Celulares',  1),
(6,  'Notebooks',  1),
(7,  'Calçados',   2),
(8,  'Roupas',     2),
(9,  'Móveis',     3),
(10, 'Iluminação', 3),
(11, 'Fitness',    4);

-- 2) PRODUTO
-- colunas: sku, nome, descricao, marca, peso(kg), altura, largura, profundidade (cm),
--          preco_custo, preco_venda, desconto(%), qtde_estoque, tamanho, cor,
--          id_categoria, sku_produto_principal
-- 2a) produtos principais (estoque 0, só agrupam as variações) e produtos simples
INSERT INTO Produto VALUES
(1,  'Tênis Runner Pro',       'Tênis de corrida com amortecimento e cabedal respirável', 'Velocity',  0.60, 12,  32,  14,  180.00,  399.90,  0, 0,  NULL, NULL,     7,  NULL),
(5,  'Camiseta Dry Fit',       'Camiseta esportiva de secagem rápida em poliamida',       'UrbanWear', 0.18, 2,   30,  25,  25.00,   69.90,   0, 0,  NULL, NULL,     8,  NULL),
(8,  'Smartphone X10 128GB',   'Smartphone 6,5 polegadas, 128 GB, câmera tripla e 5G',    'TechOne',   0.19, 15.5, 7.5, 0.8, 1200.00, 1799.90, 0, 0,  NULL, NULL,     5,  NULL),
(11, 'Notebook Ultra 14',      'Notebook 14 polegadas Full HD, 16 GB de RAM, SSD 512 GB', 'TechOne',   1.40, 1.8, 32,  22,  3200.00, 4299.00, 5, 15, NULL, NULL,     6,  NULL),
(12, 'Sofá Retrátil 3 Lugares','Sofá retrátil e reclinável em tecido suede',              'CasaViva',  38.00, 90, 210, 95,  1400.00, 2399.00, 0, 8,  NULL, 'Cinza',  9,  NULL),
(13, 'Luminária de Mesa LED',  'Luminária articulada com três níveis de brilho',          'CasaViva',  0.70, 40,  15,  15,  35.00,   89.90,   0, 70, NULL, 'Branco', 10, NULL),
(14, 'Halter Emborrachado 5kg','Halter hexagonal emborrachado de 5 kg (unidade)',         'Velocity',  5.00, 12,  30,  12,  45.00,   89.90,   0, 100,NULL, NULL,     11, NULL),
(15, 'Fone Bluetooth Pulse',   'Fone sem fio com cancelamento de ruído e estojo',         'TechOne',   0.25, 18,  16,  8,   110.00,  249.90,  0, 55, NULL, 'Preto',  1,  NULL);

-- 2b) variações (precisam do principal já gravado; mesma categoria do principal)
INSERT INTO Produto VALUES
(2,  'Tênis Runner Pro 40 Preto',  'Tênis de corrida com amortecimento e cabedal respirável', 'Velocity',  0.58, 12, 31, 14, 180.00, 399.90,  0,  25, 40,   'Preto',   7, 1),
(3,  'Tênis Runner Pro 42 Preto',  'Tênis de corrida com amortecimento e cabedal respirável', 'Velocity',  0.62, 12, 32, 14, 180.00, 399.90,  0,  30, 42,   'Preto',   7, 1),
(4,  'Tênis Runner Pro 42 Branco', 'Tênis de corrida com amortecimento e cabedal respirável', 'Velocity',  0.62, 12, 32, 14, 180.00, 399.90,  15, 20, 42,   'Branco',  7, 1),
(6,  'Camiseta Dry Fit Azul',      'Camiseta esportiva de secagem rápida em poliamida',       'UrbanWear', 0.18, 2,  30, 25, 25.00,  69.90,   0,  50, NULL, 'Azul',    8, 5),
(7,  'Camiseta Dry Fit Preta',     'Camiseta esportiva de secagem rápida em poliamida',       'UrbanWear', 0.18, 2,  30, 25, 25.00,  69.90,   10, 60, NULL, 'Preta',   8, 5),
(9,  'Smartphone X10 128GB Grafite','Smartphone 6,5 polegadas, 128 GB, câmera tripla e 5G',   'TechOne',   0.19, 15.5, 7.5, 0.8, 1200.00, 1799.90, 10, 40, NULL, 'Grafite', 5, 8),
(10, 'Smartphone X10 128GB Azul',  'Smartphone 6,5 polegadas, 128 GB, câmera tripla e 5G',    'TechOne',   0.19, 15.5, 7.5, 0.8, 1200.00, 1799.90, 0,  35, NULL, 'Azul',    5, 8);

-- 3) FOTO (várias por produto, cada uma com descrição alternativa)
INSERT INTO Foto (id_foto, url, descricao, sku) VALUES
(1,  'https://img.lojaexemplo.com.br/tenis-runner-preto-1.jpg',   'Tênis Runner Pro preto, vista lateral',        3),
(2,  'https://img.lojaexemplo.com.br/tenis-runner-preto-2.jpg',   'Tênis Runner Pro preto, solado',               3),
(3,  'https://img.lojaexemplo.com.br/tenis-runner-branco-1.jpg',  'Tênis Runner Pro branco, vista lateral',       4),
(4,  'https://img.lojaexemplo.com.br/camiseta-dryfit-azul-1.jpg', 'Camiseta Dry Fit azul, frente',                6),
(5,  'https://img.lojaexemplo.com.br/camiseta-dryfit-preta-1.jpg','Camiseta Dry Fit preta, frente',               7),
(6,  'https://img.lojaexemplo.com.br/x10-grafite-1.jpg',          'Smartphone X10 grafite, traseira',             9),
(7,  'https://img.lojaexemplo.com.br/x10-grafite-2.jpg',          'Smartphone X10 grafite, tela acesa',           9),
(8,  'https://img.lojaexemplo.com.br/x10-azul-1.jpg',             'Smartphone X10 azul, traseira',                10),
(9,  'https://img.lojaexemplo.com.br/notebook-ultra-1.jpg',       'Notebook Ultra 14 polegadas aberto',           11),
(10, 'https://img.lojaexemplo.com.br/sofa-retratil-1.jpg',        'Sofá retrátil cinza em sala de estar',         12),
(11, 'https://img.lojaexemplo.com.br/luminaria-led-1.jpg',        'Luminária de mesa LED acesa',                  13),
(12, 'https://img.lojaexemplo.com.br/halter-5kg-1.jpg',           'Halter emborrachado de 5 kg',                  14),
(13, 'https://img.lojaexemplo.com.br/fone-pulse-1.jpg',           'Fone Bluetooth Pulse preto com estojo',        15);

-- 4) CLIENTE (senha guardada como hash bcrypt; CPFs fictícios com dígitos verificadores válidos)
INSERT INTO Cliente (id_cliente, nome, cpf, data_nascim, sexo, email, senha, data_cadastro) VALUES
(1, 'Mariana Oliveira Costa',  '321.654.987-91', '1995-03-14', 'Feminino',  'mariana.costa@email.com',  crypt('mari@2026',   gen_salt('bf')), '2025-11-20'),
(2, 'Rafael Mendes Lima',      '456.123.789-55', '1990-07-02', 'Masculino', 'rafael.lima@email.com',    crypt('rafa#123',    gen_salt('bf')), '2026-01-08'),
(3, 'Juliana Prado Rocha',     '789.321.654-91', '1988-11-25', 'Feminino',  'ju.rocha@email.com',       crypt('ju*2026',     gen_salt('bf')), '2026-02-17'),
(4, 'Carlos Eduardo Nunes',    '147.258.369-82', '1985-01-30', 'Masculino', 'cadu.nunes@email.com',     crypt('cadu!456',    gen_salt('bf')), '2026-03-05'),
(5, 'Beatriz Almeida Freitas', '258.369.147-37', '2000-09-09', 'Feminino',  'bia.freitas@email.com',    crypt('bia$789',     gen_salt('bf')), '2026-05-22'),
(6, 'Thiago Ribeiro Santos',   '369.147.258-37', '1998-12-18', 'Masculino', 'thiago.santos@email.com',  crypt('thi@go321',   gen_salt('bf')), '2026-08-01');

-- 5) ENDERECO (PK composta: id_cliente + id_endereco)
INSERT INTO Endereco (id_endereco, id_cliente, tipo, logradouro, numero, bairro, complemento, cidade, estado, cep) VALUES
(1, 1, 'principal',          'Rua das Palmeiras',      120, 'Centro',        'Apto 31',  'Florianópolis', 'SC', 88010000),
(2, 1, 'trabalho',           'Av. Beira Mar Norte',    980, 'Agronômica',    'Sala 504', 'Florianópolis', 'SC', 88025000),
(3, 2, 'principal',          'Rua XV de Novembro',     455, 'Centro',        NULL,       'Blumenau',      'SC', 89010000),
(4, 3, 'principal',          'Rua Marechal Deodoro',   78,  'Centro',        'Casa 2',   'Curitiba',      'PR', 80010000),
(5, 3, 'entrega alternativa','Av. Sete de Setembro',   2210,'Batel',         'Bloco B',  'Curitiba',      'PR', 80230000),
(6, 4, 'principal',          'Rua dos Andradas',       640, 'Centro Histórico', NULL,    'Porto Alegre',  'RS', 90020000),
(7, 5, 'principal',          'Rua Barão de Jaguara',   300, 'Centro',        'Apto 12',  'Campinas',      'SP', 13010000),
(8, 6, 'principal',          'Av. Higienópolis',       1500,'Centro',        NULL,       'Londrina',      'PR', 86010000);

-- 6) CUPOM (qtd_usadas começa em 0: quem incrementa é o gatilho 02)
INSERT INTO Cupom (id_cupom, codigo, valor, tipo_desconto, validade, qtd_usadas, qtd_usos_permitidos) VALUES
(1, 'BEMVINDO10', 10.00, 'percentual',  '2026-12-31', 0, 100),
(2, 'DESC20REAIS',20.00, 'valor_fixo',  '2026-12-31', 0, 50),
(3, 'BLACK25',    25.00, 'percentual',  '2026-11-30', 0, 2),    -- só 2 usos: bom para testar o limite
(4, 'NATAL15',    15.00, 'percentual',  '2025-12-25', 0, 100);  -- vencido: bom para testar o gatilho 02

-- 7) HISTORICO_PRECO (preços antigos; o preço atual de cada produto já foi registrado
--    automaticamente pelo gatilho 05 no INSERT de Produto, com a data de hoje)
INSERT INTO Historico_Preco (data_vigencia, sku, preco) VALUES
('2026-03-01', 3,  359.90),
('2026-07-01', 3,  379.90),
('2026-02-10', 9,  1999.90),
('2026-06-15', 9,  1899.90),
('2026-04-01', 11, 4599.00),
('2026-08-01', 11, 4399.00),
('2026-05-05', 12, 2599.00),
('2026-06-01', 15, 279.90);

-- 8) CARRINHO_ITEM (itens que ainda não viraram pedido)
INSERT INTO Carrinho_Item (id_cliente, sku, quantidade) VALUES
(4, 2,  1),
(4, 14, 2),
(5, 15, 1),
(6, 12, 1),
(6, 6,  2);

-- 9) PEDIDO: todos nascem 'aguardando_pagamento' com valores zerados.
--    Subtotal/total são calculados pelo gatilho 08 quando os itens entram.
--    O cupom (quando existe) é validado e contado pelo gatilho 02.
INSERT INTO Pedido (id_pedido, numero, data_hora, status, subtotal, frete, total, desconto, id_cliente_entrega, id_endereco_entrega, id_cupom) VALUES
(1, 1001, '2026-08-28 10:15', 'aguardando_pagamento', 0, 25.00, 0, 0, 1, 1, 1),
(2, 1002, '2026-09-05 14:30', 'aguardando_pagamento', 0, 18.90, 0, 0, 2, 3, NULL),
(3, 1003, '2026-09-20 13:10', 'aguardando_pagamento', 0, 14.50, 0, 0, 3, 4, NULL),
(4, 1004, '2026-10-04 09:05', 'aguardando_pagamento', 0, 32.50, 0, 0, 3, 5, 2),
(5, 1005, '2026-10-05 19:40', 'aguardando_pagamento', 0, 45.00, 0, 0, 4, 6, NULL),
(6, 1006, '2026-10-06 11:20', 'aguardando_pagamento', 0, 15.00, 0, 0, 5, 7, 3),
(7, 1007, '2026-10-07 08:50', 'aguardando_pagamento', 0, 12.00, 0, 0, 1, 2, 3),
(8, 1008, '2026-10-08 16:00', 'aguardando_pagamento', 0, 22.00, 0, 0, 6, 8, NULL);

-- 10) ITEM_PEDIDO (gatilho 03 confere e baixa o estoque; gatilho 08 recalcula o pedido)
INSERT INTO Item_Pedido (id_pedido, sku, quantidade) VALUES
(1, 3,  1),
(1, 7,  2),
(2, 9,  1),
(3, 15, 1),
(3, 13, 1),
(4, 11, 1),
(5, 12, 1),
(5, 13, 2),
(6, 10, 1),
(7, 6,  3),
(8, 14, 4),
(8, 4,  1);

-- 11) PAGAMENTO (um por pedido; no cartão, o valor da parcela vem do total já calculado)
INSERT INTO Pagamento (id_pagamento, id_pedido, tipo, dados_especif, num_parcelas, valor_parcelas)
SELECT 1, id_pedido, 'cartao_credito', 'Mastercard final 8821', 3, ROUND(total / 3, 2)
FROM Pedido WHERE id_pedido = 1;

INSERT INTO Pagamento (id_pagamento, id_pedido, tipo, dados_especif, num_parcelas, valor_parcelas)
SELECT 3, id_pedido, 'cartao_credito', 'Visa final 1903', 2, ROUND(total / 2, 2)
FROM Pedido WHERE id_pedido = 3;

INSERT INTO Pagamento (id_pagamento, id_pedido, tipo, dados_especif, num_parcelas, valor_parcelas)
SELECT 4, id_pedido, 'cartao_credito', 'Visa final 5570', 10, ROUND(total / 10, 2)
FROM Pedido WHERE id_pedido = 4;

INSERT INTO Pagamento (id_pagamento, id_pedido, tipo, dados_especif, num_parcelas, valor_parcelas) VALUES
(2, 2, 'pix',    'Chave PIX: loja@lojaexemplo.com.br',     NULL, NULL),
(5, 5, 'boleto', 'Boleto venc. 2026-10-12 cod. 7788005',   NULL, NULL),
(6, 6, 'pix',    'Chave PIX: loja@lojaexemplo.com.br',     NULL, NULL),
(7, 7, 'pix',    'Chave PIX: loja@lojaexemplo.com.br',     NULL, NULL),
(8, 8, 'boleto', 'Boleto venc. 2026-10-13 cod. 7788008',   NULL, NULL);

-- 12) STATUS: avança respeitando o fluxo (o gatilho 09 barra retrocesso)
UPDATE Pedido SET status = 'pago'         WHERE id_pedido IN (1, 2, 3, 4, 5, 6);
UPDATE Pedido SET status = 'em_separacao' WHERE id_pedido IN (1, 2, 3, 4, 5);
UPDATE Pedido SET status = 'enviado'      WHERE id_pedido IN (1, 2, 3, 4);

-- 13) EVENTO_ENTREGA (o evento 'entregue' dispara o gatilho 06 e muda o status do pedido)
INSERT INTO Evento_Entrega (id_evento, id_pedido, tipo_evento, data_hora) VALUES
(1,  1, 'saiu_para_entrega', '2026-08-30 08:30'),
(2,  1, 'em_transito',       '2026-08-30 15:10'),
(3,  1, 'em_rota_de_entrega','2026-09-01 09:00'),
(4,  1, 'entregue',          '2026-09-01 14:25'),
(5,  2, 'saiu_para_entrega', '2026-09-07 07:50'),
(6,  2, 'em_transito',       '2026-09-07 18:00'),
(7,  2, 'em_rota_de_entrega','2026-09-08 08:40'),
(8,  2, 'entregue',          '2026-09-08 11:15'),
(9,  3, 'saiu_para_entrega', '2026-09-22 10:00'),
(10, 3, 'em_transito',       '2026-09-22 20:30'),
(11, 3, 'em_rota_de_entrega','2026-09-24 08:10'),
(12, 3, 'entregue',          '2026-09-24 13:45'),
(13, 4, 'saiu_para_entrega', '2026-10-07 10:00'),
(14, 4, 'em_transito',       '2026-10-08 06:45');

-- 14) CANCELAMENTO: o gatilho 04 devolve estoque e o uso do cupom
UPDATE Pedido SET status = 'cancelado' WHERE id_pedido = 7;

-- 15) AVALIACAO (o gatilho 01 só aceita de quem comprou e já recebeu o produto)
INSERT INTO Avaliacao (sku, id_cliente, nota, comentario, data) VALUES
(3,  1, 5, 'Muito confortável, serviu perfeitamente.',      '2026-09-03'),
(7,  1, 4, 'Tecido leve, secou rápido no treino.',          '2026-09-03'),
(9,  2, 5, 'Câmera excelente e bateria dura o dia todo.',   '2026-09-10'),
(15, 3, 3, NULL,                                            '2026-09-26'),
(13, 3, 4, 'Boa luminosidade, braço firme.',                '2026-09-26');

-- 16) Ajusta as sequências (os ids acima foram informados na mão)
SELECT setval(pg_get_serial_sequence('categoria',      'id_categoria'), (SELECT MAX(id_categoria) FROM Categoria));
SELECT setval(pg_get_serial_sequence('produto',        'sku'),          (SELECT MAX(sku)          FROM Produto));
SELECT setval(pg_get_serial_sequence('foto',           'id_foto'),      (SELECT MAX(id_foto)      FROM Foto));
SELECT setval(pg_get_serial_sequence('cliente',        'id_cliente'),   (SELECT MAX(id_cliente)   FROM Cliente));
SELECT setval(pg_get_serial_sequence('endereco',       'id_endereco'),  (SELECT MAX(id_endereco)  FROM Endereco));
SELECT setval(pg_get_serial_sequence('cupom',          'id_cupom'),     (SELECT MAX(id_cupom)     FROM Cupom));
SELECT setval(pg_get_serial_sequence('pedido',         'id_pedido'),    (SELECT MAX(id_pedido)    FROM Pedido));
SELECT setval(pg_get_serial_sequence('pagamento',      'id_pagamento'), (SELECT MAX(id_pagamento) FROM Pagamento));
SELECT setval(pg_get_serial_sequence('evento_entrega', 'id_evento'),    (SELECT MAX(id_evento)    FROM Evento_Entrega));
