package br.udesc.ecommerce.model;

public class Categoria {

    private Integer idCategoria;
    private String nome;
    private Integer idCategoriaPai;
    private String nomePai;

    public Integer getIdCategoria() { return idCategoria; }
    public void setIdCategoria(Integer idCategoria) { this.idCategoria = idCategoria; }

    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }

    public Integer getIdCategoriaPai() { return idCategoriaPai; }
    public void setIdCategoriaPai(Integer idCategoriaPai) { this.idCategoriaPai = idCategoriaPai; }

    public String getNomePai() { return nomePai; }
    public void setNomePai(String nomePai) { this.nomePai = nomePai; }

    /** Ex.: "Eletrônicos › Celulares" para subcategorias. */
    public String getNomeCompleto() {
        return nomePai == null ? nome : nomePai + " › " + nome;
    }
}
