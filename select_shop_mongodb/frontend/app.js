// Funções usadas por todas as páginas.

// Fala com o servidor Python (a API) e devolve a resposta já convertida de JSON para objeto JavaScript.
// Se o servidor responder com erro, lança uma exceção com a mensagem que ele mandou.
async function api(caminho, metodo = "GET", corpo = null) {
    const opcoes = { method: metodo, headers: { "Content-Type": "application/json" } };
    if (corpo) opcoes.body = JSON.stringify(corpo);      // objeto JavaScript -> texto JSON

    let resposta;
    try {
        resposta = await fetch(caminho, opcoes);         // faz o pedido ao servidor e espera a resposta
    } catch (erro) {
        throw new Error("Não foi possível falar com o servidor.");
    }
    if (resposta.status === 204) return null;            // 204 = deu certo, sem conteúdo para devolver
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.detail);     // o servidor manda a mensagem de erro em "detail"
    return dados;
}

// Evita que um texto digitado vire código HTML na página (segurança).
function esc(texto) {
    return String(texto ?? "").replace(/[&<>"']/g, (c) =>
        ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// 399.9 -> "R$ 399,90"
function moeda(valor) {
    return Number(valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

// "2026-09-05" -> "05/09/2026"
function dataBR(iso) {
    const [ano, mes, dia] = iso.slice(0, 10).split("-");
    return `${dia}/${mes}/${ano}`;
}

// Mostra uma caixa de aviso no topo da página (tipo: "success" = verde, "danger" = vermelho).
function mostrarAlerta(tipo, texto) {
    document.getElementById("alertas").innerHTML = `<div class="alert alert-${tipo}">${esc(texto)}</div>`;
}

// Muda de página levando uma mensagem de sucesso na URL (?msg=...).
function irPara(pagina, mensagem) {
    const url = new URL(pagina, location.href);
    if (mensagem) url.searchParams.set("msg", mensagem);
    location.href = url;
}

// Se a URL trouxe uma mensagem (?msg=...), mostra no topo.
function mostrarMensagemDaURL() {
    const mensagem = new URLSearchParams(location.search).get("msg");
    if (mensagem) mostrarAlerta("success", mensagem);
}

// Lê os campos de um formulário (pelos ids) e monta um objeto para enviar à API. Campo vazio vira null.
function lerCampos(ids) {
    const dados = {};
    ids.forEach((id) => {
        const valor = document.getElementById(id).value;
        dados[id] = valor === "" ? null : valor;
    });
    return dados;
}

// Faz o contrário: coloca os valores de um objeto nos campos do formulário.
function preencherCampos(ids, objeto) {
    ids.forEach((id) => { document.getElementById(id).value = objeto[id] ?? ""; });
}

// Nome bonito e cor de cada status de pedido.
const STATUS = {
    aguardando_pagamento: ["Aguardando pagamento", "secondary"],
    pago: ["Pago", "info"],
    em_separacao: ["Em separação", "warning"],
    enviado: ["Enviado", "primary"],
    entregue: ["Entregue", "success"],
    cancelado: ["Cancelado", "danger"],
};

function badgeStatus(status) {
    const [nome, cor] = STATUS[status];
    return `<span class="badge text-bg-${cor}">${nome}</span>`;
}

// "2026-09-05T14:30:00" -> "05/09/2026 14:30"
function dataHoraBR(iso) {
    return `${dataBR(iso)} ${iso.slice(11, 16)}`;
}
