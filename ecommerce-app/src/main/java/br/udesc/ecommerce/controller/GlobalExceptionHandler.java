package br.udesc.ecommerce.controller;

import org.springframework.dao.DataAccessException;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ExceptionHandler;

import br.udesc.ecommerce.service.RegraNegocioException;

@ControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler({RegraNegocioException.class, DataAccessException.class})
    public String tratar(Exception e, Model model) {
        model.addAttribute("erro", MensagemErro.de(e));
        return "erro";
    }
}
