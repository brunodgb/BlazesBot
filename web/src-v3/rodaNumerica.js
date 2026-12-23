/* ---------- A roda do mouse nos campos numéricos ----------

   Porte do ouvinte global do legado (`web/main.js`), pedido do usuário. Faltava
   na Vue: rolar sobre um campo numérico rolava o painel atrás dele.

   As três regras vêm do legado, todas medidas:
   1. AVISAR a tela: `input` e `change` depois de mudar o valor -- sem eles o
      `v-model` (e o rótulo de % dos controles deslizantes) ficam desatualizados
      em silêncio.
   2. RESPEITAR `min` E `max`: o slot de venda é 1..24, e rolar até 30 só
      produzia erro na hora de salvar.
   3. ARREDONDAR PELA CASA DECIMAL DO PASSO: 0,5 + 0,1 dá 0.6000000000000001 em
      ponto flutuante, e esse texto ia direto para dentro do campo.

   PASSO INTEIRO > 1: a roda anda numa GRADE (multiplos do passo + min + max).

   `data-passo-roda` troca o passo só da roda (o controle deslizante de 1 em 1
   anda de 5 em 5 na roda). `Shift` multiplica por 10: é convenção de interface
   e dispensa um segundo passo para atravessar a faixa inteira. */

const MULTIPLICADOR_COM_SHIFT = 10;

function casasDecimais(passo) {
  const texto = String(passo);
  const ponto = texto.indexOf(".");
  return ponto < 0 ? 0 : texto.length - ponto - 1;
}

function aoRolar(e) {
  const campo = e.target;
  if (!(campo instanceof HTMLInputElement)) return;
  if (campo.type !== "number" && campo.type !== "range") return;
  if (campo.disabled || campo.readOnly) return;

  const declarado = Number(campo.dataset.passoRoda ?? campo.step);
  const passo = (Number.isFinite(declarado) && declarado > 0 ? declarado : 1)
    * (e.shiftKey ? MULTIPLICADOR_COM_SHIFT : 1);

  // Campo em branco vale o mínimo (ou zero): rolar sobre um campo vazio tem que
  // dar um número, nunca `NaN`.
  const lido = Number(campo.value);
  const atual = Number.isFinite(lido) && campo.value !== "" ? lido : (Number(campo.min) || 0);

  const subindo = e.deltaY < 0;
  const minimo = campo.min === "" ? null : Number(campo.min);
  const maximo = campo.max === "" ? null : Number(campo.max);
  let novo;
  if (Number.isInteger(passo) && passo > 1) {
    // GRADE FIXA (pedido do usuario, 01/12/2026): a roda cai nos multiplos do
    // passo, mais o minimo e o maximo do campo. 1 -> 5 -> 10 ... -> 100, e nunca
    // 91 -> 96 -> 100. Valor fora da grade vai ao vizinho dela.
    novo = subindo ? (Math.floor(atual / passo) + 1) * passo
                   : (Math.ceil(atual / passo) - 1) * passo;
    if (subindo && maximo !== null && novo > maximo) novo = maximo;
    if (!subindo && minimo !== null && novo < minimo) novo = minimo;
  } else {
    novo = atual + (subindo ? passo : -passo);
  }
  if (minimo !== null && novo < minimo) novo = minimo;
  if (maximo !== null && novo > maximo) novo = maximo;
  novo = Number(novo.toFixed(casasDecimais(passo)));

  // O campo CONSOME a roda mesmo já no limite: rolar sobre um campo nunca move
  // o painel atrás dele, senão o gesto viraria loteria perto das pontas.
  e.preventDefault();
  if (novo === atual) return;
  campo.value = String(novo);
  campo.dispatchEvent(new Event("input", { bubbles: true }));
  campo.dispatchEvent(new Event("change", { bubbles: true }));
}

export function instalarRodaNumerica() {
  // `passive: false` é obrigatório: ouvinte passivo não pode `preventDefault`,
  // e o painel rolaria junto.
  document.addEventListener("wheel", aoRolar, { passive: false });
}
