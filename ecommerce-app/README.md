# Loja Virtual — Sistema de Controle de E-commerce

Trabalho prático de Banco de Dados II (UDESC). Aplicação web em **Java 17 + Spring Boot** com **PostgreSQL**,
organizada em três camadas.

## Arquitetura em três camadas

| Camada | Pacote / pasta | Responsabilidade |
|---|---|---|
| Apresentação | `controller` + `resources/templates` | Telas (Thymeleaf + Bootstrap), recebe formulários e mostra mensagens |
| Negócio | `service` | Validações e regras (CPF, e-mail, senha, preços, variação de produto...) |
| Persistência | `repository` + `model` | Entidades e acesso ao banco com SQL explícito (`JdbcTemplate`) |

Fluxo: `Controller → Service → Repository → PostgreSQL`. As regras de integridade que dependem de várias
tabelas continuam no banco, nos gatilhos (`banco/02_gatilhos_e_funcoes.sql`), e a aplicação mostra ao
usuário a mensagem que o gatilho devolve.

## Funcionalidades (inserção e consulta)

- **Produtos / Categorias**: listar com filtro por categoria e busca por nome, ver detalhes com histórico de
  preços, cadastrar produto e variações (tamanho/cor).
- **Clientes / Endereços**: listar e buscar, cadastrar cliente (senha criptografada com bcrypt via `pgcrypto`),
  cadastrar vários endereços por cliente (entidade fraca, chave composta).

## Como executar

1. Instale **JDK 17+**, **Maven** e **PostgreSQL**.
2. Crie o banco e rode os scripts nesta ordem:
   ```bash
   createdb -U postgres ecommerce
   psql -U postgres -d ecommerce -f banco/01_ddl.sql
   psql -U postgres -d ecommerce -f banco/02_gatilhos_e_funcoes.sql
   psql -U postgres -d ecommerce -f banco/03_povoamento.sql
   ```
   (`banco/04_testes_gatilhos.sql` é opcional: comandos que devem falhar, para demonstrar os gatilhos.)
3. Ajuste usuário e senha em `src/main/resources/application.properties`.
4. Suba a aplicação e abra <http://localhost:8080>:
   ```bash
   mvn spring-boot:run
   ```

## Observações
- As telas usam Bootstrap por CDN (precisa de internet ao abrir o sistema).
- O CEP é `INTEGER` no banco; a aplicação devolve o zero à esquerda ao exibir (ex.: `01310-100`).
