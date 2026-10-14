package br.udesc.ecommerce.repository;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;

import br.udesc.ecommerce.model.Cliente;

@Repository
public class ClienteRepository {

    private static final String SELECT_BASE = """
            SELECT id_cliente, nome, cpf, data_nascim, sexo, email, data_cadastro
            FROM Cliente
            """;

    private static final RowMapper<Cliente> MAPPER = (rs, i) -> {
        Cliente c = new Cliente();
        c.setIdCliente(rs.getInt("id_cliente"));
        c.setNome(rs.getString("nome"));
        c.setCpf(rs.getString("cpf"));
        c.setDataNascim(rs.getObject("data_nascim", LocalDate.class));
        c.setSexo(rs.getString("sexo"));
        c.setEmail(rs.getString("email"));
        c.setDataCadastro(rs.getObject("data_cadastro", LocalDate.class));
        return c;
    };

    private final JdbcTemplate jdbc;

    public ClienteRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<Cliente> listar(String busca) {
        StringBuilder sql = new StringBuilder(SELECT_BASE);
        List<Object> args = new ArrayList<>();
        if (busca != null && !busca.isBlank()) {
            sql.append(" WHERE LOWER(nome) LIKE ? OR LOWER(email) LIKE ? OR cpf LIKE ?");
            String termo = "%" + busca.trim().toLowerCase() + "%";
            args.add(termo);
            args.add(termo);
            args.add("%" + busca.trim() + "%");
        }
        sql.append(" ORDER BY nome");
        return jdbc.query(sql.toString(), MAPPER, args.toArray());
    }

    public Optional<Cliente> buscarPorId(int idCliente) {
        List<Cliente> lista = jdbc.query(SELECT_BASE + " WHERE id_cliente = ?", MAPPER, idCliente);
        return lista.stream().findFirst();
    }

    public boolean existeCpf(String cpf) {
        Boolean existe = jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM Cliente WHERE cpf = ?)", Boolean.class, cpf);
        return Boolean.TRUE.equals(existe);
    }

    /** A senha é criptografada no próprio banco (pgcrypto, bcrypt) e a data de cadastro é a de hoje. */
    public int inserir(Cliente c) {
        String sql = """
                INSERT INTO Cliente (nome, cpf, data_nascim, sexo, email, senha, data_cadastro)
                VALUES (?, ?, ?, ?, ?, crypt(?, gen_salt('bf')), CURRENT_DATE)
                RETURNING id_cliente
                """;
        Integer id = jdbc.queryForObject(sql, Integer.class,
                c.getNome(), c.getCpf(), c.getDataNascim(), c.getSexo(), c.getEmail(), c.getSenha());
        return id;
    }
}
