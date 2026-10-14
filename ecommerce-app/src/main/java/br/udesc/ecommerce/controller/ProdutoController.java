package br.udesc.ecommerce.controller;

import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

import br.udesc.ecommerce.model.Produto;
import br.udesc.ecommerce.service.ProdutoService;
import br.udesc.ecommerce.service.RegraNegocioException;

@Controller
@RequestMapping("/produtos")
public class ProdutoController {

    private final ProdutoService service;

    public ProdutoController(ProdutoService service) {
        this.service = service;
    }

    @GetMapping
    public String listar(@RequestParam(required = false) Integer categoria,
                         @RequestParam(required = false) String busca,
                         Model model) {
        model.addAttribute("produtos", service.listar(categoria, busca));
        model.addAttribute("categorias", service.categorias());
        model.addAttribute("categoriaSelecionada", categoria);
        model.addAttribute("busca", busca);
        return "produtos/lista";
    }

    @GetMapping("/novo")
    public String novo(Model model) {
        model.addAttribute("produto", new Produto());
        carregarOpcoes(model);
        return "produtos/form";
    }

    @PostMapping
    public String salvar(@ModelAttribute("produto") Produto produto,
                         Model model,
                         RedirectAttributes redirect) {
        try {
            int sku = service.cadastrar(produto);
            redirect.addFlashAttribute("sucesso", "Produto cadastrado com o SKU " + sku + ".");
            return "redirect:/produtos/" + sku;
        } catch (RegraNegocioException | DataAccessException e) {
            model.addAttribute("erro", MensagemErro.de(e));
            carregarOpcoes(model);
            return "produtos/form";
        }
    }

    @GetMapping("/{sku}")
    public String detalhe(@PathVariable int sku, Model model) {
        model.addAttribute("produto", service.buscar(sku));
        model.addAttribute("historico", service.historico(sku));
        return "produtos/detalhe";
    }

    private void carregarOpcoes(Model model) {
        model.addAttribute("categorias", service.categorias());
        model.addAttribute("principais", service.principais());
    }
}
