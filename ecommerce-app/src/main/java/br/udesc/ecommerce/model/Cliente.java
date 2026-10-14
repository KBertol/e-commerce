package br.udesc.ecommerce.model;

import java.time.LocalDate;

import org.springframework.format.annotation.DateTimeFormat;

public class Cliente {

    private Integer idCliente;
    private String nome;
    private String cpf;

    @DateTimeFormat(iso = DateTimeFormat.ISO.DATE)
    private LocalDate dataNascim;

    private String sexo;
    private String email;
    private String senha; // só usada na entrada do formulário; nunca é lida do banco
    private LocalDate dataCadastro;

    public Integer getIdCliente() { return idCliente; }
    public void setIdCliente(Integer idCliente) { this.idCliente = idCliente; }

    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }

    public String getCpf() { return cpf; }
    public void setCpf(String cpf) { this.cpf = cpf; }

    public LocalDate getDataNascim() { return dataNascim; }
    public void setDataNascim(LocalDate dataNascim) { this.dataNascim = dataNascim; }

    public String getSexo() { return sexo; }
    public void setSexo(String sexo) { this.sexo = sexo; }

    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = email; }

    public String getSenha() { return senha; }
    public void setSenha(String senha) { this.senha = senha; }

    public LocalDate getDataCadastro() { return dataCadastro; }
    public void setDataCadastro(LocalDate dataCadastro) { this.dataCadastro = dataCadastro; }
}
