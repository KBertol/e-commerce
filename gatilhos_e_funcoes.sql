--gatilhos e funções do e-commerce 
--01 VITOR: Avaliação só de quem comprou 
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
		AND ip.sku = NEW.sku AND p.id_cliente_entrega = NEW.id_cleinte 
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

--02 KARLA: Cupom válido e com saldo de uso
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

--03 VITOR: Estoque suficiente
/*bloquear INSERT em Item_Pedido se quantidade pedida > Produto.qtde_estoque disponível.*/
CREATE OR REPLACE FUNCTION verifica_estoque()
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

	RETURN NEW;
END;
$$
LANGUAGE plpgsql;

CREATE TRIGGER trg_verifica_estoque
BEFORE INSERT ON Item_Pedido
FOR EACH ROW
EXECUTE FUNCTION verifica_estoque();

--04 KARLA: Baixa de estoque automática 
/*ao inserir uma linha em Item_Pedido, decrementamos Produto.qtde_estoque 
na mesma transação (e, se o pedido for cancelado, repomos).*/
CREATE OR REPLACE FUNCTION atualiza_estoque()
RETURNS TRIGGER AS 
$$
DECLARE
	v_qtde_estoque INTEGER;
BEGIN
	SELECT qtde_estoque INTO v_qtde_estoque
	FROM Produto 
	WHERE sku = NEW.sku;

	
END;
$$
LANGUAGE plpgsql;
CREATE TRIGGER trg_atualiza_estoque
FOR EACH ROW
EXECUTE FUNCTION atualiza_estoque();

--05 KARLA: Histórico de preço automático
/*sempre que Produto.preco_venda for alterado (UPDATE), inserimos automaticamente 
uma linha em Historico_Preco com a data de vigência.*/
CREATE OR REPLACE FUNCTION adiciona_historico_automatico()
RETURNS TRIGGER AS 
$$
DECLARE
BEGIN
END;
$$
LANGUAGE plpgsql;
CREATE TRIGGER trg_adiciona_historico_automatico
FOR EACH ROW
EXECUTE FUNCTION adiciona_historico_automatico();

--06 VITOR: Status do pedido reagindo a eventos de entrega
/*ao inserir um novo EventoEntrega com tipo_evento = 'entregue', 
atualizamos automaticamente Pedido.status para entregue.*/
CREATE OR REPLACE FUNCTION atualiza_status_pedido()
RETURNS TRIGGER AS 
$$
DECLARE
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