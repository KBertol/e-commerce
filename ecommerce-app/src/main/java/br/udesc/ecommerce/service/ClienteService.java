package br.udesc.ecommerce.service;

import java.time.LocalDate;
import java.util.List;

import org.springframework.stereotype.Service;

import br.udesc.ecommerce.model.Cliente;
import br.udesc.ecommerce.model.Endereco;
import br.udesc.ecommerce.repository.ClienteRepository;
import br.udesc.ecommerce.repository.EnderecoRepository;

@Service
public class ClienteService {

    private final ClienteRepository clientes;
    private final EnderecoRepository enderecos;

    public ClienteService(ClienteRepository clientes, EnderecoRepository enderecos) {
        this.clientes = clientes;
        this.enderecos = enderecos;
    }

    public List<Cliente> listar(String busca) {
        return clientes.listar(busca);
    }

    public Cliente buscar(int idCliente) {
        return clientes.buscarPorId(idCliente)
                .orElseThrow(() -> new RegraNegocioException("Cliente " + idCliente + " não encontrado."));
    }

    public List<Endereco> enderecosDe(int idCliente) {
        return enderecos.listarPorCliente(idCliente);
    }

    public int cadastrar(Cliente c) {
        c.setNome(limpar(c.getNome()));
        c.setEmail(limpar(c.getEmail()));

        if (c.getNome() == null) {
            throw new RegraNegocioException("Informe o nome do cliente.");
        }
        if (c.getNome().length() > 100) {
            throw new RegraNegocioException("O nome pode ter no máximo 100 caracteres.");
        }

        String digitos = c.getCpf() == null ? "" : c.getCpf().replaceAll("\\D", "");
        if (!cpfValido(digitos)) {
            throw new RegraNegocioException("CPF inválido.");
        }
        String cpf = digitos.substring(0, 3) + "." + digitos.substring(3, 6) + "."
                + digitos.substring(6, 9) + "-" + digitos.substring(9);
        if (clientes.existeCpf(cpf)) {
            throw new RegraNegocioException("Já existe um cliente cadastrado com o CPF " + cpf + ".");
        }
        c.setCpf(cpf);

        if (c.getDataNascim() == null || !c.getDataNascim().isBefore(LocalDate.now())) {
            throw new RegraNegocioException("Informe uma data de nascimento válida (no passado).");
        }
        if (c.getEmail() == null || !c.getEmail().matches("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$")) {
            throw new RegraNegocioException("Informe um e-mail válido.");
        }
        if (c.getEmail().length() > 50) {
            throw new RegraNegocioException("O e-mail pode ter no máximo 50 caracteres.");
        }
        if (c.getSenha() == null || c.getSenha().length() < 6) {
            throw new RegraNegocioException("A senha deve ter pelo menos 6 caracteres.");
        }
        return clientes.inserir(c);
    }

    public void adicionarEndereco(int idCliente, Endereco e) {
        buscar(idCliente); // garante que o cliente existe

        e.setIdCliente(idCliente);
        e.setLogradouro(limpar(e.getLogradouro()));
        e.setBairro(limpar(e.getBairro()));
        e.setComplemento(limpar(e.getComplemento()));
        e.setCidade(limpar(e.getCidade()));
        e.setTipo(limpar(e.getTipo()));
        String estado = limpar(e.getEstado());
        e.setEstado(estado == null ? null : estado.toUpperCase());
        e.setCep(e.getCep() == null ? "" : e.getCep().replaceAll("\\D", ""));

        if (e.getTipo() == null) {
            throw new RegraNegocioException("Informe o tipo do endereço (principal, trabalho...).");
        }
        if (e.getLogradouro() == null || e.getBairro() == null || e.getCidade() == null) {
            throw new RegraNegocioException("Logradouro, bairro e cidade são obrigatórios.");
        }
        if (e.getNumero() == null || e.getNumero() <= 0) {
            throw new RegraNegocioException("Informe o número do endereço.");
        }
        if (e.getEstado() == null || !e.getEstado().matches("[A-Z]{2}")) {
            throw new RegraNegocioException("Informe o estado com 2 letras (ex.: SC).");
        }
        if (!e.getCep().matches("\\d{8}")) {
            throw new RegraNegocioException("O CEP deve ter 8 dígitos.");
        }
        enderecos.inserir(e);
    }

    /** Confere os dois dígitos verificadores do CPF. */
    private static boolean cpfValido(String cpf) {
        if (cpf.length() != 11 || cpf.chars().distinct().count() == 1) {
            return false;
        }
        for (int t = 9; t < 11; t++) {
            int soma = 0;
            for (int i = 0; i < t; i++) {
                soma += (cpf.charAt(i) - '0') * (t + 1 - i);
            }
            int digito = (soma * 10 % 11) % 10;
            if (digito != cpf.charAt(t) - '0') {
                return false;
            }
        }
        return true;
    }

    private static String limpar(String texto) {
        if (texto == null || texto.isBlank()) {
            return null;
        }
        return texto.trim();
    }
}
