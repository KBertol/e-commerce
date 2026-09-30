--gatilhos e funções do e-commerce 
--01 VITOR: Avaliação só de quem comprou 
/*bloquear INSERT em Avaliacao se não existir 
um Item_Pedido (via Pedido com status entregue) daquele sku pra aquele 
id_cliente. Regra clássica de e-commerce, e é impossível de expressar só 
com FK/CHECK porque envolve cruzar três tabelas.*/

--02 KARLA: Cupom válido e com saldo de uso
/*antes de aceitar um id_cupom num Pedido, checar validade >= hoje e 
qtd_usadas < qtd_usos_permitidos. Um CHECK normal não consegue comparar 
duas colunas de tabelas diferentes.*/

--03 VITOR: Estoque suficiente
/*bloquear INSERT em Item_Pedido se quantidade pedida > Produto.qtde_estoque disponível.*/

--04 KARLA: Baixa de estoque automática 
/*ao inserir uma linha em Item_Pedido, decrementar Produto.qtde_estoque 
na mesma transação (e, se o pedido for cancelado, repor).*/

--05 KARLA: Histórico de preço automático
/*sempre que Produto.preco_venda for alterado (UPDATE), inserir automaticamente 
uma linha em Historico_Preco com a data de vigência. Isso conecta diretamente 
duas tabelas que já existem no seu esquema e mostra bem o "porquê" 
de ter Historico_Preco.*/

--06 VITOR: Status do pedido reagindo a eventos de entrega
/*ao inserir um novo EventoEntrega com tipo_evento = 'entregue', atualizar 
automaticamente Pedido.status para entregue.*/