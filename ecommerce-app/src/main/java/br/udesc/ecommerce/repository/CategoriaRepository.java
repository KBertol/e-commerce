package br.udesc.ecommerce.repository;

import java.util.List;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;

import br.udesc.ecommerce.model.Categoria;

@Repository
public class CategoriaRepository {

    private static final RowMapper<Categoria> MAPPER = (rs, i) -> {
        Categoria c = new Categoria();
        c.setIdCategoria(rs.getInt("id_categoria"));
        c.setNome(rs.getString("nome"));
        c.setIdCategoriaPai(rs.getObject("id_categoria_pai", Integer.class));
        c.setNomePai(rs.getString("nome_pai"));
        return c;
    };

    private final JdbcTemplate jdbc;

    public CategoriaRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /** Categorias raiz seguidas das suas subcategorias. */
    public List<Categoria> listarTodas() {
        String sql = """
                SELECT c.id_categoria, c.nome, c.id_categoria_pai, p.nome AS nome_pai
                FROM Categoria c
                LEFT JOIN Categoria p ON p.id_categoria = c.id_categoria_pai
                ORDER BY COALESCE(p.nome, c.nome), (p.id_categoria IS NOT NULL), c.nome
                """;
        return jdbc.query(sql, MAPPER);
    }
}
