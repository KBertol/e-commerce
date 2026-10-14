package br.udesc.ecommerce.controller;

import org.springframework.core.NestedExceptionUtils;

/** Converte exceções em texto amigável (inclusive as mensagens dos gatilhos do PostgreSQL). */
final class MensagemErro {

    private MensagemErro() {
    }

    static String de(Throwable erro) {
        Throwable raiz = NestedExceptionUtils.getMostSpecificCause(erro);
        String mensagem = raiz.getMessage();
        if (mensagem == null || mensagem.isBlank()) {
            return "Ocorreu um erro inesperado.";
        }
        // Mensagens do PostgreSQL vêm como "ERROR: texto\n  Where: função..."; ficamos só com o texto.
        String primeiraLinha = mensagem.split("\n")[0];
        if (primeiraLinha.startsWith("ERROR: ")) {
            primeiraLinha = primeiraLinha.substring("ERROR: ".length());
        }
        return primeiraLinha;
    }
}
