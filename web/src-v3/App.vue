<template>
  <TitleBar />

  <div class="flex min-h-0 flex-1">
    <SidebarNav />

    <!-- Só o painel interno rola; o corpo não. -->
    <main class="relative min-h-0 flex-1 overflow-hidden bg-surface">
      <!--
        `v-if` e não `v-show`: a aba que sai é DESMONTADA. O estado que precisa
        sobreviver à troca (log, ferramentas do diagnóstico em curso) vive nos
        composables, que são de módulo -- então desmontar não perde nada e o
        `v-if` ainda poupa o custo de manter cinco painéis vivos.
      -->
      <LimiteDeErro :key="secaoAtiva">
      <TabContas v-if="secaoAtiva === 'contas'" />
      <TabCliente v-else-if="secaoAtiva === 'cliente'" />
      <TabEstatisticas v-else-if="secaoAtiva === 'estatisticas'" />
      <TabQuedas v-else-if="secaoAtiva === 'quedas'" key="quedas" />
      <TabQuedas v-else-if="secaoAtiva === 'mortes'" key="mortes" tipo="mortes" />
      <TabLog v-else-if="secaoAtiva === 'log'" />
      <TabCaves v-else-if="secaoAtiva === 'caves'" />
      <TabTutorial v-else-if="secaoAtiva === 'tutorial'" />
      </LimiteDeErro>
    </main>
  </div>

  <!-- AS CAMADAS, de baixo para cima: o painel de edição (100), a janela dos
       itens que ele abre (200), a lupa do print (250), o aviso que nunca pode
       nascer escondido (350), o balão de ajuda (400) e, por cima de tudo, a
       confirmação que bloqueia (500). -->
  <PainelEditarConta />
  <ModalLixo />
  <ModalConfirmar />
  <Toast />
</template>

<script setup>
import { onMounted } from "vue";
import TitleBar from "./components/layout/TitleBar.vue";
import SidebarNav from "./components/layout/SidebarNav.vue";
import TabContas from "./components/tabs/TabContas.vue";
import TabCliente from "./components/tabs/TabCliente.vue";
import TabEstatisticas from "./components/tabs/TabEstatisticas.vue";
import TabQuedas from "./components/tabs/TabQuedas.vue";
import TabLog from "./components/tabs/TabLog.vue";
import TabCaves from "./components/tabs/TabCaves.vue";
import TabTutorial from "./components/tabs/TabTutorial.vue";
import PainelEditarConta from "./components/modals/editor/PainelEditarConta.vue";
import ModalLixo from "./components/modals/ModalLixo.vue";
import ModalConfirmar from "./components/modals/ModalConfirmar.vue";
import Toast from "./components/common/Toast.vue";
import LimiteDeErro from "./components/common/LimiteDeErro.vue";
import { useBot } from "./composables/useBot";

const { secaoAtiva, inicializar } = useBot();

// O pywebview injeta `window.pywebview` DEPOIS da página carregar; quem espera
// é o `aguardarPronto()` lá dentro.
onMounted(inicializar);
</script>
