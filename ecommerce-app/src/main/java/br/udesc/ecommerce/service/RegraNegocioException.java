package br.udesc.ecommerce.service;

/** Violação de uma regra de negócio, com mensagem pronta para o usuário. */
public class RegraNegocioException extends RuntimeException {

    public RegraNegocioException(String mensagem) {
        super(mensagem);
    }
}
