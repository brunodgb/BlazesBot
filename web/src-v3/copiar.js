// COPIAR PARA A ÁREA DE TRANSFERÊNCIA, com a reserva que funciona no app.
//
// `navigator.clipboard` exige contexto seguro, e o app roda em `file://` pelo
// WebView2: lá ele pode recusar. A reserva com `execCommand("copy")` sobre um
// <textarea> fora da tela é o caminho que funciona. Um lugar só para as três
// cópias da tela (log inteiro, linha do log, relatório de quedas).
export async function copiarTexto(texto) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(texto);
      return true;
    }
  } catch (_) {
    // recusado: cai na reserva
  }
  try {
    const ta = document.createElement("textarea");
    ta.value = texto;
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(ta);
    return ok;
  } catch (_) {
    return false;
  }
}
