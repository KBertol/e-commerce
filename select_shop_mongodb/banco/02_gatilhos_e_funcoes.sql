--gatilhos e funções do e-commerce 

--01: Avaliação só de quem comprou 
/*bloqueamos INSERT em Avaliacao se não existir 
um Item_Pedido (via Pedido com status entregue) daquele sku pra aquele 
id_cliente.*/
CREATE OR REPLACE FUNCTION verifica_avaliacao()
RETURNS TRIGGER AS 
$$
DECLARE
BEGIN
	IF NOT EXISTS (
		SELECT 1 FROM Item_Pedido ip
		JOIN Pedido p ON ip.id_pedido = p.id_pedido
		WHERE LOWER(p.status) = 'entregue' 
		AND ip.sku = NEW.sku AND p.id_cliente_entrega = NEW.id_cliente 
	) THEN
		RAISE EXCEPTION	'O cliente % não comprou o item %, logo não pode fazer a avaliação!', NEW.id_cliente, NEW.sku;
	END IF;

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;
CREATE TRIGGER trg_verifica_avaliacao
BEFORE INSERT ON Avaliacao
FOR EACH ROW
EXECUTE FUNCTION verifica_avaliacao();

--02: Cupom válido e com saldo de uso
/*antes de aceitar um id_cupom num Pedido, checamos validade >= hoje e 
qtd_usadas < qtd_usos_permitidos.*/
CREATE OR REPLACE FUNCTION validade_cupom()
RETURNS TRIGGER AS
$$
DECLARE
	v_validade DATE;
	v_usadas INTEGER;
	v_permitidas INTEGER;
BEGIN
	IF NEW.id_cupom IS NULL THEN 
		RETURN NEW;
	END IF;
	
	SELECT validade, qtd_usadas, qtd_usos_permitidos
	INTO v_validade, v_usadas, v_permitidas
	FROM Cupom
	WHERE id_cupom = NEW.id_cupom;

	IF NOT FOUND THEN
		RAISE EXCEPTION 'Cupom id % não encontrado', NEW.id_cupom;
	END IF;

	IF v_validade < CURRENT_DATE THEN
		RAISE EXCEPTION 'Cupom expirado (validade %)', v_validade;
	END IF;

	IF v_usadas + 1 > v_permitidas THEN 
		RAISE EXCEPTION 'Cupom usado % vezes, limite de % usos', 
			v_usadas, v_permitidas;
	END IF;

	UPDATE Cupom 
	SET qtd_usadas = qtd_usadas + 1
	WHERE id_cupom = NEW.id_cupom;

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_validade_cupom
BEFORE INSERT OR UPDATE OF id_cupom ON Pedido
FOR EACH ROW
EXECUTE FUNCTION validade_cupom();

--03: Estoque suficiente
/*bloquear INSERT em Item_Pedido se quantidade pedida > Produto.qtde_estoque 
disponível e decrementar se puder.*/
CREATE OR REPLACE FUNCTION verifica_e_baixa_estoque()
RETURNS TRIGGER AS 
$$
DECLARE
	v_qtde_estoque INTEGER;
BEGIN
	SELECT qtde_estoque INTO v_qtde_estoque
	FROM Produto 
	WHERE sku = NEW.sku;

	IF NEW.quantidade > v_qtde_estoque THEN 
		RAISE EXCEPTION 'Estoque indisponível. Estoque: % produtos',
			v_qtde_estoque;
	END IF;

	UPDATE Produto
	SET qtde_estoque = qtde_estoque - NEW.quantidade
	WHERE sku = NEW.sku;

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_verifica_e_baixa_estoque
BEFORE INSERT ON Item_Pedido
FOR EACH ROW
EXECUTE FUNCTION verifica_e_baixa_estoque();

--04: Baixa de estoque automática 
/*quando um pedido muda de status para 'cancelado', devolve ao estoque
a quantidade de cada item que estava naquele pedido.*/
CREATE OR REPLACE FUNCTION atualiza_estoque_cancelamento()
RETURNS TRIGGER AS 
$$
DECLARE
	r RECORD;
BEGIN
	IF NEW.status = 'cancelado' AND OLD.status <> 'cancelado' THEN
		FOR r IN SELECT sku, quantidade FROM Item_Pedido
		WHERE id_pedido = NEW.id_pedido
		LOOP
			UPDATE Produto SET qtde_estoque = qtde_estoque + r.quantidade
			WHERE sku = r.sku;
		END LOOP;

		IF NEW.id_cupom IS NOT NULL THEN 
			UPDATE Cupom SET qtd_usadas = qtd_usadas - 1
			WHERE id_cupom = NEW.id_cupom;
		END IF;
	END IF;

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;
CREATE TRIGGER trg_atualiza_estoque_cancelamento
AFTER UPDATE OF status ON Pedido
FOR EACH ROW
EXECUTE FUNCTION atualiza_estoque_cancelamento();


--05: Histórico de preço automático
/*sempre que Produto.preco_venda for alterado (UPDATE), inserimos automaticamente 
uma linha em Historico_Preco com a data de vigência.*/
CREATE OR REPLACE FUNCTION adiciona_historico_automatico()
RETURNS TRIGGER AS 
$$
BEGIN
	IF TG_OP = 'INSERT' OR NEW.preco_venda IS DISTINCT FROM OLD.preco_venda THEN
		INSERT INTO Historico_Preco(data_vigencia, sku, preco)
		VALUES(CURRENT_DATE, NEW.sku, NEW.preco_venda)
		ON CONFLICT (data_vigencia, sku) DO UPDATE SET preco = EXCLUDED.preco;
	END IF;

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_adiciona_historico_insert
AFTER INSERT ON Produto
FOR EACH ROW
EXECUTE FUNCTION adiciona_historico_automatico();

CREATE TRIGGER trg_adiciona_historico_update
AFTER UPDATE OF preco_venda ON Produto
FOR EACH ROW
EXECUTE FUNCTION adiciona_historico_automatico();


--06: Status do pedido reagindo a eventos de entrega
/*ao inserir um novo EventoEntrega com tipo_evento = 'entregue', 
atualizamos automaticamente Pedido.status para entregue.*/
CREATE OR REPLACE FUNCTION atualiza_status_pedido()
RETURNS TRIGGER AS 
$$
BEGIN
	UPDATE Pedido SET status = 'entregue' WHERE NEW.id_pedido = id_pedido;
	RETURN NEW;
END;
$$
LANGUAGE plpgsql;
CREATE TRIGGER trg_atualiza_status_pedido
AFTER INSERT ON Evento_Entrega
FOR EACH ROW
WHEN (LOWER(NEW.tipo_evento) = 'entregue')
EXECUTE FUNCTION atualiza_status_pedido();

--07: Autorrelacionamento de Produto sem ciclo/aninhamento
/*impede que sku_produto_principal aponte pra si mesmo ou pra um produto
que já é, ele mesmo, uma variação (evita encadeamento de variações).*/
CREATE OR REPLACE FUNCTION verifica_variacao_produto()
RETURNS TRIGGER AS
$$
DECLARE
	v_sku_principal INT;
	v_categoria_principal INT;
BEGIN
	IF NEW.sku_produto_principal IS NULL THEN
		RETURN NEW;
	END IF;

	IF NEW.sku_produto_principal = NEW.sku THEN
		RAISE EXCEPTION 'Produto % não pode ser variação de si mesmo', 
			NEW.sku;
	END IF;

	SELECT sku_produto_principal, id_categoria INTO v_sku_principal, v_categoria_principal
	FROM Produto
	WHERE sku = NEW.sku_produto_principal;

	IF v_sku_principal IS NOT NULL THEN
		RAISE EXCEPTION 'Produto % já é uma variação (do produto %) e não pode ser principal de outra variação',
			NEW.sku_produto_principal, v_sku_principal;
	END IF;

	IF NEW.id_categoria <> v_categoria_principal THEN
		RAISE EXCEPTION 'A variação deve pertencer a mesma categoria % do produto principal', 
			v_categoria_principal;
	END IF;

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_verifica_variacao_produto
BEFORE INSERT OR UPDATE OF sku_produto_principal ON Produto
FOR EACH ROW
EXECUTE FUNCTION verifica_variacao_produto();

--08: Recalcular Pedido.subtotal/total a partir dos itens
/*toda vez que um Item_Pedido é inserido, alterado ou removido, recalcular subtotal 
(soma de quantidade × preço dos itens) e total do pedido correspondente.*/
CREATE OR REPLACE FUNCTION recalcular_sub_total()
RETURNS TRIGGER AS
$$
DECLARE
	v_subtotal NUMERIC;
	v_id_pedido INTEGER;
	v_id_cupom INTEGER;
	v_tipo_desconto VARCHAR(50);
	v_valor_cupom NUMERIC;
	v_desconto NUMERIC;
BEGIN
	IF TG_OP = 'DELETE' THEN
		v_id_pedido := OLD.id_pedido;
	ELSE
		v_id_pedido := NEW.id_pedido;
	END IF;
	
	SELECT id_cupom INTO v_id_cupom 
	FROM Pedido WHERE id_pedido = v_id_pedido;

	-- preço unitário já com o desconto (%) do produto, igual ao que o catálogo mostra
	SELECT COALESCE(SUM(ip.quantidade * ROUND(p.preco_venda * (1 - COALESCE(p.desconto, 0) / 100), 2)), 0)
	INTO v_subtotal
	FROM Item_Pedido ip
	JOIN Produto p ON p.sku = ip.sku
	WHERE ip.id_pedido = v_id_pedido;
	
	IF v_id_cupom IS NOT NULL THEN
		SELECT tipo_desconto, valor INTO v_tipo_desconto, v_valor_cupom
		FROM Cupom WHERE id_cupom = v_id_cupom;

		IF v_tipo_desconto = 'percentual' THEN
			v_desconto := ROUND(v_subtotal * (v_valor_cupom / 100), 2);
		ELSE
			v_desconto := v_valor_cupom;
		END IF;
	ELSE
		v_desconto := 0;
	END IF;

	UPDATE Pedido
	SET subtotal = v_subtotal,
	    desconto = v_desconto,
	    total = v_subtotal + COALESCE(frete, 0) - v_desconto
	WHERE id_pedido = v_id_pedido;

	IF TG_OP = 'DELETE' THEN
		RETURN OLD;
	ELSE
		RETURN NEW;
	END IF;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_recalcular_sub_total_pedido
AFTER INSERT OR UPDATE OF quantidade OR DELETE ON Item_Pedido
FOR EACH ROW
EXECUTE FUNCTION recalcular_sub_total();

CREATE TRIGGER trg_recalcular_desconto_cupom
AFTER UPDATE OF id_cupom ON Pedido
FOR EACH ROW
WHEN (NEW.id_cupom IS DISTINCT FROM OLD.id_cupom)
EXECUTE FUNCTION recalcular_sub_total();

-- 09: Impedir retrocesso de status do pedido
/* bloquear um UPDATE que tente voltar status de 'entregue' pra 'pago', por exemplo (ou de qualquer estado "mais avançado" pra um "mais atrás" no fluxo aguardando_pagamento → pago → em_separacao → enviado → entregue, com cancelado podendo ocorrer a qualquer momento).*/
CREATE OR REPLACE FUNCTION impede_retrocesso_status_pedido()
RETURNS TRIGGER AS
$$
DECLARE
	v_status_antigo INTEGER;
	v_novo_status INTEGER;
BEGIN
	IF OLD.status = NEW.status THEN 
		RETURN NEW;
	END IF;
	
	IF OLD.status IN ('entregue', 'cancelado') THEN 
		RAISE EXCEPTION 'Pedido % já esta em estado final, não pode alterar status %',
			NEW.id_pedido, OLD.status;
	END IF;
	
	IF NEW.status = 'cancelado' THEN 
		RETURN NEW;
	END IF;
	
	v_status_antigo := CASE OLD.status
		WHEN 'aguardando_pagamento' THEN 1
		WHEN 'pago' THEN 2
		WHEN 'em_separacao' THEN 3
		WHEN 'enviado' THEN 4
		WHEN 'entregue' THEN 5
		ELSE NULL
	END;
	
	v_novo_status := CASE NEW.status
		WHEN 'aguardando_pagamento' THEN 1
		WHEN 'pago' THEN 2
		WHEN 'em_separacao' THEN 3
		WHEN 'enviado' THEN 4
		WHEN 'entregue' THEN 5
		ELSE NULL
	END;
	
	IF v_status_antigo IS NULL OR v_novo_status IS NULL THEN 
		RAISE EXCEPTION 'Status % ou % é invalido', OLD.status, NEW.status;
	END IF;
	
	IF v_novo_status < v_status_antigo THEN 
		RAISE EXCEPTION 'Não é possível retroceder o status do pedido % de % para %',
			NEW.id_pedido, OLD.status, NEW.status;
	END IF;
	
	RETURN NEW;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_impede_retrocesso_status_pedido
BEFORE UPDATE OF status ON Pedido
FOR EACH ROW
EXECUTE FUNCTION impede_retrocesso_status_pedido();
