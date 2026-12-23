# Caixa do conhecimento (Cloudflare, grátis)

O bot de cada amigo (`.exe`) manda, uma vez por dia, o que aprendeu: o censo de
mobs (`data/mobs`), as linhas novas do `data/mundo.jsonl` (sem o login) e a
grade de `data/grades` quando ela muda. A caixa só guarda. No PC do dono,
`python -m blazesbot.tools.juntar_conhecimento --online --commit` baixa, confere,
junta na base `conhecimento/mobs` e commita.

Plano grátis do Workers + KV, sem cartão: 100 mil pedidos/dia, 1.000 escritas/dia
(2 por envio), 1 GB guardado. Cada pacote tem ~0,8 MB e sai da caixa quando é
juntado.

## Montar (uma vez)

1. Crie a conta em <https://dash.cloudflare.com/sign-up> (só e-mail e senha) e
   confirme o e-mail.
2. Num terminal, nesta pasta (`cloudflare\conhecimento`):
   ```
   npx wrangler login
   npx wrangler kv namespace create CONHECIMENTO
   ```
   O segundo comando mostra um `id = "..."`: cole no `wrangler.toml`, no lugar
   de `COLE_AQUI_O_ID_DO_KV`.
3. Gere a senha do dono e guarde-a (ela NUNCA vai para o repositório):
   ```
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   npx wrangler secret put TOKEN
   ```
   (cole a senha quando pedir) e, no mesmo PC:
   ```
   setx BLAZES_CONHECIMENTO_TOKEN "<a mesma senha>"
   ```
4. Publique:
   ```
   npx wrangler deploy
   ```
   Ele mostra a URL, `https://blazes-conhecimento.<seu-nome>.workers.dev`. Essa
   URL vai em `blazesbot/core/envio_de_conhecimento.URL`; daí o pacote seguinte
   já manda.

## Rotas

- `POST /enviar` (o bot): cabeçalho `X-PC` (32 hex), corpo gzip, até 20 MB, um
  por PC a cada 12 h.
- `GET /lista`, `GET /envio?chave=`, `DELETE /envio?chave=` (só com
  `Authorization: Bearer <TOKEN>`).

Fonte suspeita (pontos falsos de mob entortam a rota): apague
`data/contribuicoes/pc-<id>/` e rode `juntar_conhecimento` de novo.
