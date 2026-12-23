<template>
  <!-- O TIPO VIRA ÍCONE E COR, e não só texto. Antes o "ok", o "erro" e o
       "info" chegavam ao mesmo balão cinza -- o erro de iniciar e o "log
       copiado" tinham exatamente a mesma cara. Clicar dispensa. -->
  <Transition name="aviso">
    <div
      v-if="visivel"
      :key="id"
      class="aviso-flutuante"
      :class="'aviso-' + familia"
      :role="familia === 'erro' ? 'alert' : 'status'"
      @click="fecharToast"
    >
      <component :is="icone" :size="16" weight="fill" class="aviso-icone" aria-hidden="true" />
      <span class="aviso-texto">{{ mensagem }}</span>
    </div>
  </Transition>
</template>

<script setup>
import { computed } from "vue";
import { PhCheckCircle, PhInfo, PhWarningCircle } from "@phosphor-icons/vue";
import { useToast } from "../../composables/useToast";

const { visivel, mensagem, tipo, id, fecharToast } = useToast();

// "err" e "erro" são o mesmo tipo: os dois nomes circulam pelo código (o
// legado usa os dois), e a tela não pode depender de qual foi escrito.
const familia = computed(() => {
  if (tipo.value === "ok") return "ok";
  if (tipo.value === "erro" || tipo.value === "err") return "erro";
  return "info";
});

const icone = computed(() => ({ ok: PhCheckCircle, erro: PhWarningCircle }[familia.value] || PhInfo));
</script>

<style>
@layer components {
  .aviso-flutuante {
    position: fixed;
    bottom: 22px;
    left: 50%;
    /* Acima das janelas (editor 100, itens 200): um "seleção importada" nascia
       ESCONDIDO atrás da janela dos itens. Acima dele, só o balão de ajuda (400)
       e a confirmação (500). */
    z-index: 350;
    display: flex;
    align-items: flex-start;
    gap: 9px;
    max-width: min(560px, calc(100vw - 48px));
    padding: 9px 16px 9px 12px;
    border: 1px solid var(--color-line);
    border-radius: var(--raio-lg);
    background: color-mix(in srgb, var(--color-panel) 94%, transparent);
    backdrop-filter: blur(10px);
    box-shadow: var(--brilho-topo), var(--sombra-3);
    color: var(--color-ink);
    font-size: 12px;
    font-weight: 600;
    line-height: 1.45;
    cursor: pointer;
    transform: translateX(-50%);
  }

  .aviso-icone {
    flex-shrink: 0;
    margin-top: 1px;
    color: var(--color-accent);
  }

  .aviso-texto {
    white-space: pre-line;
  }

  .aviso-ok .aviso-icone {
    color: var(--color-ok);
  }

  .aviso-erro {
    border-color: rgb(239 68 68 / 0.45);
  }

  .aviso-erro .aviso-icone {
    color: var(--color-err);
  }
}

/* A entrada sobe 10px com um fio de desfoque; a saída é mais curta e só
   desce 4px. O `translateX(-50%)` da centralização entra em TODOS os quadros,
   senão o aviso pularia para o lado durante a animação. */
.aviso-enter-active {
  transition: opacity var(--dur-3) var(--curva-saida), transform var(--dur-3) var(--curva-saida),
    filter var(--dur-3) var(--curva-saida);
}

.aviso-leave-active {
  transition: opacity var(--dur-1) var(--curva-sumir), transform var(--dur-1) var(--curva-sumir);
}

.aviso-enter-from {
  opacity: 0;
  transform: translate(-50%, 10px);
  filter: blur(4px);
}

.aviso-leave-to {
  opacity: 0;
  transform: translate(-50%, 4px);
}
</style>
