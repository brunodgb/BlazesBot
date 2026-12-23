// A CAIXA DO CONHECIMENTO (28/11/2026): recebe o pacote que o bot de cada PC
// manda (`blazesbot/core/envio_de_conhecimento.py`) e guarda como veio. Só o
// dono (com o TOKEN) lista, baixa e apaga (`tools/juntar_conhecimento --online`).
// Não interpreta o pacote: a conferência de verdade é na junção, no PC do dono
// (plano grátis = ~10 ms de CPU por pedido, não dá para descomprimir MB aqui).

const PC = /^[0-9a-f]{32}$/;
const CHAVE = /^env:[0-9a-f]{32}:\d{13}$/;
// O `POST /enviar` é público (o bot de cada amigo manda sem senha), e o X-PC é
// escolhido pelo cliente: o freio é por IP e por dia, e o pacote vence sozinho.
const MAXIMO = 8 * 1024 * 1024;        // bytes por pacote (o real: ~0,8 MB)
const POR_IP = 3;                      // pacotes por IP a cada 12 h
const POR_DIA = 150;                   // pacotes no total por dia (KV grátis: 1.000 escritas)
const DOZE_HORAS = 12 * 3600;
const VALIDADE = 30 * 86400;           // pacote não juntado em 30 dias some

const resposta = (corpo, status = 200) => new Response(corpo, { status });

async function dono(req, env) {
  const veio = new TextEncoder().encode(req.headers.get("Authorization") || "");
  const certo = new TextEncoder().encode(`Bearer ${env.TOKEN || ""}`);
  return Boolean(env.TOKEN) && veio.byteLength === certo.byteLength
    && crypto.subtle.timingSafeEqual(veio, certo);
}

async function enviar(req, env) {
  const pc = req.headers.get("X-PC") || "";
  if (!PC.test(pc)) return resposta("pc", 400);
  const tamanho = Number(req.headers.get("Content-Length") || 0);
  if (!tamanho || tamanho > MAXIMO) return resposta("tamanho", 413);
  const chaveIp = `ip:${req.headers.get("CF-Connecting-IP") || "?"}`;
  const chaveDia = `dia:${new Date().toISOString().slice(0, 10)}`;
  // Contadores aproximados (o KV é eventualmente consistente): freio, não cofre.
  const doIp = Number(await env.CONHECIMENTO.get(chaveIp) || 0);
  const doDia = Number(await env.CONHECIMENTO.get(chaveDia) || 0);
  if (doIp >= POR_IP || doDia >= POR_DIA) return resposta("cedo", 429);
  const corpo = await req.arrayBuffer();
  const b = new Uint8Array(corpo);
  if (corpo.byteLength > MAXIMO || b[0] !== 0x1f || b[1] !== 0x8b) return resposta("formato", 400);
  const agora = Date.now();
  await env.CONHECIMENTO.put(`env:${pc}:${agora}`, corpo,
    { metadata: { n: corpo.byteLength }, expirationTtl: VALIDADE });
  await env.CONHECIMENTO.put(chaveIp, String(doIp + 1), { expirationTtl: DOZE_HORAS });
  await env.CONHECIMENTO.put(chaveDia, String(doDia + 1), { expirationTtl: 2 * 86400 });
  return resposta("ok");
}

async function lista(env) {
  const chaves = [];
  let cursor;
  do {
    const pagina = await env.CONHECIMENTO.list({ prefix: "env:", cursor });
    chaves.push(...pagina.keys.map((k) => ({ chave: k.name, n: k.metadata?.n })));
    cursor = pagina.list_complete ? undefined : pagina.cursor;
  } while (cursor);
  return Response.json(chaves);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "POST" && url.pathname === "/enviar") return enviar(req, env);
    if (!(await dono(req, env))) return resposta("nao", 401);
    if (req.method === "GET" && url.pathname === "/lista") return lista(env);
    const chave = url.searchParams.get("chave") || "";
    if (url.pathname !== "/envio" || !CHAVE.test(chave)) return resposta("?", 404);
    if (req.method === "GET") {
      const corpo = await env.CONHECIMENTO.get(chave, { type: "arrayBuffer" });
      return corpo ? new Response(corpo) : resposta("sumiu", 404);
    }
    if (req.method === "DELETE") {
      await env.CONHECIMENTO.delete(chave);
      return resposta("ok");
    }
    return resposta("?", 405);
  },
};
