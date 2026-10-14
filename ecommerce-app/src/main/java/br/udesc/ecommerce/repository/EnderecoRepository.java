package br.udesc.ecommerce.repository;

import java.util.List;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;

import br.udesc.ecommerce.model.Endereco;

@Repository
public class EnderecoRepository {

    private static final RowMapper<Endereco> MAPPER = (rs, i) -> {
        Endereco e = new Endereco();
        e.setIdEndereco(rs.getInt("id_endereco"));
        e.setIdCliente(rs.getInt("id_cliente"));
        e.setTipo(rs.getString("tipo"));
        e.setLogradouro(rs.getString("logradouro"));
        e.setNumero(rs.getObject("numero", Integer.class));
        e.setBairro(rs.getString("bairro"));
        e.setComplemento(rs.getString("complemento"));
        e.setCidade(rs.getString("cidade"));
        e.setEstado(rs.getString("estado"));
        Integer cep = rs.getObject("cep", Integer.class);
        e.setCep(cep == null ? null : String.format("%08d", cep)); // devolve o zero à esquerda
        return e;
    };

    private final JdbcTemplate jdbc;

    public EnderecoRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<Endereco> listarPorCliente(int idCliente) {
        String sql = """
                SELECT id_endereco, id_cliente, tipo, logradouro, numero, bairro,
                       complemento, cidade, estado, cep
                FROM Endereco
                WHERE id_cliente = ?
                ORDER BY id_endereco
                """;
        return jdbc.query(sql, MAPPER, idCliente);
    }

    /** Endereço é entidade fraca: a PK é (id_cliente, id_endereco); o id_endereco vem do SERIAL. */
    public void inserir(Endereco e) {
        String sql = """
                INSERT INTO Endereco (id_cliente, tipo, logradouro, numero, bairro,
                                      complemento, cidade, estado, cep)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """;
        jdbc.update(sql, e.getIdCliente(), e.getTipo(), e.getLogradouro(), e.getNumero(),
                e.getBairro(), e.getComplemento(), e.getCidade(), e.getEstado(),
                Integer.parseInt(e.getCep()));
    }
}
