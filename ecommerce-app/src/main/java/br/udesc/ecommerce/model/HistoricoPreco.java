package br.udesc.ecommerce.model;

import java.math.BigDecimal;
import java.time.LocalDate;

public record HistoricoPreco(LocalDate dataVigencia, BigDecimal preco) {
}
