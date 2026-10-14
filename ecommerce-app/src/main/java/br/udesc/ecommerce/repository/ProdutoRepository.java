package br.udesc.ecommerce.repository;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;

import br.udesc.ecommerce.model.HistoricoPreco;
import br.udesc.ecommerce.model.Produto;

@Repository
public class ProdutoRepository {

    private static final String SELECT_BASE = """
            SELECT p.sku, p.nome, p.descricao, p.marca, p.peso, p.altura, p.largura, p.profundidade,
                   p.preco_custo, p.preco_venda, p.desconto, p.qtde_estoque, p.tamanho, p.cor,
                   p.id_categoria, c.nome AS categoria_nome,
                   p.sku_produto_principal, pp.nome AS principal_nome
            FROM Produto p
            JOIN Categoria c ON c.id_categoria = p.id_categoria
            LEFT JOIN Produto pp ON pp.sku = p.sku_produto_principal
            """;

    private static final RowMapper<Produto> MAPPER = (rs, i) -> {
        Produto p = new Produto();
        p.setSku(rs.getInt("sku"));
        p.setNome(rs.getString("nome"));
        p.setDescricao(rs.getString("descricao"));
        p.setMarca(rs.getString("marca"));
        p.setPeso(rs.getBigDecimal("peso"));
        p.setAltura(rs.getBigDecimal("altura"));
        p.setLargura(rs.getBigDecimal("largura"));
        p.setProfundidade(rs.getBigDecimal("profundidade"));
        p.setPrecoCusto(rs.getBigDecimal("preco_custo"));
        p.setPrecoVenda(rs.getBigDecimal("preco_venda"));
        p.setDesconto(rs.getBigDecimal("desconto"));
        p.setQtdeEstoque(rs.getObject("qtde_estoque", Integer.class));
        p.setTamanho(rs.getBigDecimal("tamanho"));
        p.setCor(rs.getString("cor"));
        p.setIdCategoria(rs.getInt("id_categoria"));
        p.setCategoriaNome(rs.getString("categoria_nome"));
        p.setSkuProdutoPrincipal(rs.getObject("sku_produto_principal", Integer.class));
        p.setPrincipalNome(rs.getString("principal_nome"));
        return p;
    };

    private final JdbcTemplate jdbc;

    public ProdutoRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<Produto> listar(Integer idCategoria, String busca) {
        StringBuilder sql = new StringBuilder(SELECT_BASE).append(" WHERE 1 = 1");
        List<Object> args = new ArrayList<>();
        if (idCategoria != null) {
            sql.append(" AND p.id_categoria = ?");
            args.add(idCategoria);
        }
        if (busca != null && !busca.isBlank()) {
            sql.append(" AND LOWER(p.nome) LIKE ?");
            args.add("%" + busca.trim().toLowerCase() + "%");
        }
        sql.append(" ORDER BY p.sku");
        return jdbc.query(sql.toString(), MAPPER, args.toArray());
    }

    public Optional<Produto> buscarPorSku(int sku) {
        List<Produto> lista = jdbc.query(SELECT_BASE + " WHERE p.sku = ?", MAPPER, sku);
        return lista.stream().findFirst();
    }

    /** Produtos que não são variação de outro: servem de "produto principal" no cadastro. */
    public List<Produto> listarPrincipais() {
        String sql = "SELECT sku, nome FROM Produto WHERE sku_produto_principal IS NULL ORDER BY nome";
        return jdbc.query(sql, (rs, i) -> {
            Produto p = new Produto();
            p.setSku(rs.getInt("sku"));
            p.setNome(rs.getString("nome"));
            return p;
        });
    }

    public List<HistoricoPreco> historicoDePreco(int sku) {
        String sql = "SELECT data_vigencia, preco FROM Historico_Preco WHERE sku = ? ORDER BY data_vigencia DESC";
        return jdbc.query(sql, (rs, i) -> new HistoricoPreco(
                rs.getObject("data_vigencia", java.time.LocalDate.class),
                rs.getBigDecimal("preco")), sku);
    }

    /** Insere o produto e devolve o SKU gerado. Os gatilhos do banco (07 e 05) rodam aqui. */
    public int inserir(Produto p) {
        String sql = """
                INSERT INTO Produto (nome, descricao, marca, peso, altura, largura, profundidade,
                                     preco_custo, preco_venda, desconto, qtde_estoque, tamanho, cor,
                                     id_categoria, sku_produto_principal)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING sku
                """;
        Integer sku = jdbc.queryForObject(sql, Integer.class,
                p.getNome(), p.getDescricao(), p.getMarca(),
                p.getPeso(), p.getAltura(), p.getLargura(), p.getProfundidade(),
                p.getPrecoCusto(), p.getPrecoVenda(), p.getDesconto(), p.getQtdeEstoque(),
                p.getTamanho(), p.getCor(), p.getIdCategoria(), p.getSkuProdutoPrincipal());
        return sku;
    }
}
