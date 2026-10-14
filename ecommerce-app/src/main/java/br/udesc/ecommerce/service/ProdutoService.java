package br.udesc.ecommerce.service;

import java.math.BigDecimal;
import java.util.List;

import org.springframework.stereotype.Service;

import br.udesc.ecommerce.model.Categoria;
import br.udesc.ecommerce.model.HistoricoPreco;
import br.udesc.ecommerce.model.Produto;
import br.udesc.ecommerce.repository.CategoriaRepository;
import br.udesc.ecommerce.repository.ProdutoRepository;

@Service
public class ProdutoService {

    private final ProdutoRepository produtos;
    private final CategoriaRepository categorias;

    public ProdutoService(ProdutoRepository produtos, CategoriaRepository categorias) {
        this.produtos = produtos;
        this.categorias = categorias;
    }

    public List<Produto> listar(Integer idCategoria, String busca) {
        return produtos.listar(idCategoria, busca);
    }

    public Produto buscar(int sku) {
        return produtos.buscarPorSku(sku)
                .orElseThrow(() -> new RegraNegocioException("Produto " + sku + " não encontrado."));
    }

    public List<HistoricoPreco> historico(int sku) {
        return produtos.historicoDePreco(sku);
    }

    public List<Categoria> categorias() {
        return categorias.listarTodas();
    }

    public List<Produto> principais() {
        return produtos.listarPrincipais();
    }

    /** Valida as regras do cadastro e grava; devolve o SKU gerado. */
    public int cadastrar(Produto p) {
        p.setNome(limpar(p.getNome()));
        p.setDescricao(limpar(p.getDescricao()));
        p.setMarca(limpar(p.getMarca()));
        p.setCor(limpar(p.getCor()));
        validar(p);
        if (p.getDesconto() == null) {
            p.setDesconto(BigDecimal.ZERO);
        }
        return produtos.inserir(p);
    }

    private void validar(Produto p) {
        if (p.getNome() == null) {
            throw new RegraNegocioException("Informe o nome do produto.");
        }
        if (p.getNome().length() > 100) {
            throw new RegraNegocioException("O nome pode ter no máximo 100 caracteres.");
        }
        if (p.getDescricao() != null && p.getDescricao().length() > 100) {
            throw new RegraNegocioException("A descrição pode ter no máximo 100 caracteres.");
        }
        if (p.getIdCategoria() == null) {
            throw new RegraNegocioException("Selecione a categoria do produto.");
        }
        if (p.getPrecoCusto() == null || p.getPrecoCusto().signum() < 0) {
            throw new RegraNegocioException("Informe um preço de custo válido (zero ou maior).");
        }
        if (p.getPrecoVenda() == null || p.getPrecoVenda().signum() <= 0) {
            throw new RegraNegocioException("Informe um preço de venda maior que zero.");
        }
        if (p.getDesconto() != null
                && (p.getDesconto().signum() < 0 || p.getDesconto().compareTo(BigDecimal.valueOf(100)) > 0)) {
            throw new RegraNegocioException("O desconto deve ficar entre 0% e 100%.");
        }
        if (p.getQtdeEstoque() == null || p.getQtdeEstoque() < 0) {
            throw new RegraNegocioException("Informe uma quantidade em estoque válida (zero ou maior).");
        }
        if (p.getSkuProdutoPrincipal() != null && p.getTamanho() == null && p.getCor() == null) {
            throw new RegraNegocioException("Uma variação precisa ter tamanho ou cor para se diferenciar do produto principal.");
        }
    }

    private static String limpar(String texto) {
        if (texto == null || texto.isBlank()) {
            return null;
        }
        return texto.trim();
    }
}
