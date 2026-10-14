package br.udesc.ecommerce.model;

import java.math.BigDecimal;
import java.math.RoundingMode;

public class Produto {

    private Integer sku;
    private String nome;
    private String descricao;
    private String marca;
    private BigDecimal peso;
    private BigDecimal altura;
    private BigDecimal largura;
    private BigDecimal profundidade;
    private BigDecimal precoCusto;
    private BigDecimal precoVenda;
    private BigDecimal desconto;
    private Integer qtdeEstoque;
    private BigDecimal tamanho;
    private String cor;
    private Integer idCategoria;
    private Integer skuProdutoPrincipal;

    // apenas para exibição (vêm de JOIN)
    private String categoriaNome;
    private String principalNome;

    public Integer getSku() { return sku; }
    public void setSku(Integer sku) { this.sku = sku; }

    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }

    public String getDescricao() { return descricao; }
    public void setDescricao(String descricao) { this.descricao = descricao; }

    public String getMarca() { return marca; }
    public void setMarca(String marca) { this.marca = marca; }

    public BigDecimal getPeso() { return peso; }
    public void setPeso(BigDecimal peso) { this.peso = peso; }

    public BigDecimal getAltura() { return altura; }
    public void setAltura(BigDecimal altura) { this.altura = altura; }

    public BigDecimal getLargura() { return largura; }
    public void setLargura(BigDecimal largura) { this.largura = largura; }

    public BigDecimal getProfundidade() { return profundidade; }
    public void setProfundidade(BigDecimal profundidade) { this.profundidade = profundidade; }

    public BigDecimal getPrecoCusto() { return precoCusto; }
    public void setPrecoCusto(BigDecimal precoCusto) { this.precoCusto = precoCusto; }

    public BigDecimal getPrecoVenda() { return precoVenda; }
    public void setPrecoVenda(BigDecimal precoVenda) { this.precoVenda = precoVenda; }

    public BigDecimal getDesconto() { return desconto; }
    public void setDesconto(BigDecimal desconto) { this.desconto = desconto; }

    public Integer getQtdeEstoque() { return qtdeEstoque; }
    public void setQtdeEstoque(Integer qtdeEstoque) { this.qtdeEstoque = qtdeEstoque; }

    public BigDecimal getTamanho() { return tamanho; }
    public void setTamanho(BigDecimal tamanho) { this.tamanho = tamanho; }

    public String getCor() { return cor; }
    public void setCor(String cor) { this.cor = cor; }

    public Integer getIdCategoria() { return idCategoria; }
    public void setIdCategoria(Integer idCategoria) { this.idCategoria = idCategoria; }

    public Integer getSkuProdutoPrincipal() { return skuProdutoPrincipal; }
    public void setSkuProdutoPrincipal(Integer skuProdutoPrincipal) { this.skuProdutoPrincipal = skuProdutoPrincipal; }

    public String getCategoriaNome() { return categoriaNome; }
    public void setCategoriaNome(String categoriaNome) { this.categoriaNome = categoriaNome; }

    public String getPrincipalNome() { return principalNome; }
    public void setPrincipalNome(String principalNome) { this.principalNome = principalNome; }

    /** Preço de venda já com o percentual de desconto do produto aplicado. */
    public BigDecimal getPrecoComDesconto() {
        if (precoVenda == null) {
            return null;
        }
        if (desconto == null || desconto.signum() == 0) {
            return precoVenda;
        }
        BigDecimal fator = BigDecimal.ONE.subtract(
                desconto.divide(BigDecimal.valueOf(100), 4, RoundingMode.HALF_UP));
        return precoVenda.multiply(fator).setScale(2, RoundingMode.HALF_UP);
    }

    public boolean isVariacao() {
        return skuProdutoPrincipal != null;
    }

    public boolean isEmPromocao() {
        return desconto != null && desconto.signum() > 0;
    }
}
