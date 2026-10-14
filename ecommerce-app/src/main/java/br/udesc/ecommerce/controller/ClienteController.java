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

import br.udesc.ecommerce.model.Cliente;
import br.udesc.ecommerce.model.Endereco;
import br.udesc.ecommerce.service.ClienteService;
import br.udesc.ecommerce.service.RegraNegocioException;

@Controller
@RequestMapping("/clientes")
public class ClienteController {

    private final ClienteService service;

    public ClienteController(ClienteService service) {
        this.service = service;
    }

    @GetMapping
    public String listar(@RequestParam(required = false) String busca, Model model) {
        model.addAttribute("clientes", service.listar(busca));
        model.addAttribute("busca", busca);
        return "clientes/lista";
    }

    @GetMapping("/novo")
    public String novo(Model model) {
        model.addAttribute("cliente", new Cliente());
        return "clientes/form";
    }

    @PostMapping
    public String salvar(@ModelAttribute("cliente") Cliente cliente,
                         Model model,
                         RedirectAttributes redirect) {
        try {
            int id = service.cadastrar(cliente);
            redirect.addFlashAttribute("sucesso", "Cliente cadastrado. Agora adicione um endereço de entrega.");
            return "redirect:/clientes/" + id;
        } catch (RegraNegocioException | DataAccessException e) {
            model.addAttribute("erro", MensagemErro.de(e));
            return "clientes/form";
        }
    }

    @GetMapping("/{id}")
    public String detalhe(@PathVariable int id, Model model) {
        model.addAttribute("endereco", new Endereco());
        carregarDetalhe(id, model);
        return "clientes/detalhe";
    }

    @PostMapping("/{id}/enderecos")
    public String adicionarEndereco(@PathVariable int id,
                                    @ModelAttribute("endereco") Endereco endereco,
                                    Model model,
                                    RedirectAttributes redirect) {
        try {
            service.adicionarEndereco(id, endereco);
            redirect.addFlashAttribute("sucesso", "Endereço adicionado.");
            return "redirect:/clientes/" + id;
        } catch (RegraNegocioException | DataAccessException e) {
            model.addAttribute("erro", MensagemErro.de(e));
            carregarDetalhe(id, model);
            return "clientes/detalhe";
        }
    }

    private void carregarDetalhe(int id, Model model) {
        model.addAttribute("cliente", service.buscar(id));
        model.addAttribute("enderecos", service.enderecosDe(id));
    }
}
