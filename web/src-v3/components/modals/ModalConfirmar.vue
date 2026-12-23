<template>
  <!-- A CONFIRMAÇÃO É A ÚLTIMA PALAVRA: fica por cima de tudo (z 500), inclusive
       do painel de edição e da janela dos itens -- ela bloqueia, existe para
       ser respondida antes de qualquer outra coisa.

       SEM Esc E SEM CLIQUE NO FUNDO, de propósito. No portão do Iniciar o
       "não" NÃO é cancelar: é "Desligar essas e iniciar" -- uma ação. Um Esc
       mapeado para "não" dispararia essa ação sem o usuário escolher. -->
  <Transition name="veu">
    <div v-if="visivel" class="veu-confirmar">
      <Transition name="dialogo" appear>
        <div
          ref="dialogo"
          class="dialogo-confirmar"
          role="alertdialog"
          aria-modal="true"
          :aria-describedby="'msg-confirmar'"
          @keydown="(e) => prenderFoco(e, dialogo)"
        >
          <p id="msg-confirmar" class="dialogo-mensagem">{{ mensagem }}</p>
          <div class="dialogo-acoes">
            <button
              v-if="mostrarNao"
              ref="botaoNao"
              type="button"
              class="botao botao-secundario"
              @click="responder(false)"
            >
              {{ rotuloNao }}
            </button>
            <!-- Confirmar é o botão de PERIGO, como no legado: a pergunta existe
                 porque o que vem depois não tem volta (remover a conta,
                 descartar a seleção). O aviso de "Entendi" é só leitura. -->
            <button
              ref="botaoOk"
              type="button"
              class="botao"
              :class="mostrarNao ? 'botao-perigo' : 'botao-primario'"
              @click="responder(true)"
            >
              {{ rotuloOk }}
            </button>
          </div>
        </div>
      </Transition>
    </div>
  </Transition>
</template>

<script setup>
import { nextTick, ref, watch } from "vue";
import { useConfirmar } from "../../composables/useConfirmar";
import { lembrarFoco, prenderFoco } from "../../foco";

const { visivel, mensagem, rotuloOk, rotuloNao, mostrarNao, responder } = useConfirmar();

const dialogo = ref(null);
const botaoOk = ref(null);
const botaoNao = ref(null);
let devolverFoco = null;

// O FOCO ENTRA NO DIÁLOGO, no botão SEGURO: numa pergunta, o "não" (Enter
// não confirma nada irreversível por engano); num aviso, o único botão que há.
// Ao fechar, volta a quem estava com ele antes (o Cancelar da janela dos
// itens, o Remover da tabela...).
watch(visivel, async (aberto) => {
  if (!aberto) {
    devolverFoco?.();
    devolverFoco = null;
    return;
  }
  devolverFoco = lembrarFoco();
  await nextTick();
  (mostrarNao.value ? botaoNao.value : botaoOk.value)?.focus();
});
</script>

<style>
@layer components {
  /* A CAMADA MAIS ALTA DA TELA, e sozinha nela: empate de `z-index` é decidido
     pela ordem no DOM, em silêncio -- foi assim que a pergunta "descartar?" do
     legado saía ATRÁS da janela dos itens (19/09/2026). Acima do aviso (350) e
     do balão de ajuda (400). */
  .veu-confirmar {
    position: fixed;
    inset: 0;
    z-index: 500;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
    background: var(--veu);
    backdrop-filter: blur(2px);
  }

  .dialogo-confirmar {
    display: flex;
    flex-direction: column;
    gap: 18px;
    width: min(440px, 100%);
    padding: 20px 20px 16px;
    border: 1px solid var(--color-line);
    border-radius: var(--raio-xl);
    background: var(--color-surface);
    box-shadow: var(--brilho-topo), var(--sombra-4);
  }

  /* As quebras de linha da mensagem valem: o portão do Iniciar lista contas,
     uma por linha, e em texto corrido a lista virava um bloco só. */
  .dialogo-mensagem {
    margin: 0;
    font-size: 13px;
    line-height: 1.6;
    color: var(--color-ink);
    white-space: pre-line;
    user-select: text;
  }

  .dialogo-acoes {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
  }
}
</style>
