// A DURAÇÃO COMO GENTE LÊ: "3m 12s", "1h 04m 9s", "2d 3h 10m" -- do maior
// componente que existe para baixo, sem casas decimais.
//
// DEPENDÊNCIA CRUZADA (v2): nasceu dentro de `TabEstatisticas.vue` e subiu para
// cá quando o painel da conta (`PainelDaConta.vue`) passou a mostrar os mesmos
// tempos. Mexer aqui muda as duas telas.
export function formatarDuracao(segundos) {
  const tot = Math.floor(Math.max(0, segundos));
  const dias = Math.floor(tot / 86400);
  const horas = Math.floor((tot % 86400) / 3600);
  const min = Math.floor((tot % 3600) / 60);
  const seg = tot % 60;
  if (dias) return `${dias}d ${horas}h ${min}m`;
  if (horas) return `${horas}h ${min}m ${seg}s`;
  if (min) return `${min}m ${seg}s`;
  return `${seg}s`;
}
