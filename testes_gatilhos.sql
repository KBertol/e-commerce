-- TESTES DE ERRO: cada comando abaixo DEVE falhar com a mensagem do gatilho.
-- (Rode um por vez; o que falha não altera nada no banco.)

-- 02: cupom vencido
INSERT INTO Pedido (numero, data_hora, status, subtotal, frete, total, desconto, id_cliente_entrega, id_endereco_entrega, id_cupom)
VALUES (2001, now(), 'aguardando_pagamento', 0, 10, 0, 0, 2, 3, 4);

-- 03: estoque insuficiente
INSERT INTO Item_Pedido (id_pedido, sku, quantidade) VALUES (8, 12, 999);

-- 01: avaliação de quem não comprou (cliente 2 nunca comprou o sku 12)
INSERT INTO Avaliacao (sku, id_cliente, nota, comentario, data) VALUES (12, 2, 5, 'Ótimo', CURRENT_DATE);

-- 09: retrocesso de status (pedido 5 está em_separacao)
UPDATE Pedido SET status = 'pago' WHERE id_pedido = 5;

-- 09: pedido em estado final não muda mais (pedido 1 está entregue)
UPDATE Pedido SET status = 'cancelado' WHERE id_pedido = 1;

-- 07: variação de variação (sku 2 já é variação do sku 1)
UPDATE Produto SET sku_produto_principal = 2 WHERE sku = 11;

-- 02: cupom esgotado (BLACK25 tem limite de 2 usos; aqui forçamos 2 usados e tentamos um terceiro)
BEGIN;
UPDATE Cupom SET qtd_usadas = 2 WHERE id_cupom = 3;
INSERT INTO Pedido (numero, data_hora, status, subtotal, frete, total, desconto, id_cliente_entrega, id_endereco_entrega, id_cupom)
VALUES (2002, now(), 'aguardando_pagamento', 0, 10, 0, 0, 2, 3, 3);
ROLLBACK;
