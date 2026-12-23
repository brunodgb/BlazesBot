# Frente UI — árvore de janelas, visibilidade, foco, texto de diálogo

Alvo: client.exe ver.6403 (cópia `bin/client.exe`). OBSERVADO = desmontagem ou leitura ao vivo vista;
INFERIDO = dedução. Leitura ao vivo: só ReadProcessMemory, elevado, pid 61184 (cliente com threads,
no mundo, com o diálogo de um NPC aberto). Scripts: `scripts/ui_strings.py`, `ui_lua_reg.py`,
`ui_live.py`, `ui_texto.py`, `ui_edit.py`. Saídas: `dados/ui_live_61184.txt`, `ui_edit_61184.txt`.

## 1. O gerenciador de UI (singleton em 0x012CE2E0) — OBSERVADO

`uiGetglobal` (Lua) resolve "layX.frmY.ctl" chamando `0xBDDC90` com `ecx = 0x12CE2E0`
(BF6EF0). O objeto é o gerenciador da interface. Campos usados (todos conferidos na
desmontagem; os globais, também ao vivo):

| endereço | significado | prova |
|---|---|---|
| `0x12CE2E0 +0x78/+0x7C` | `std::list` das camadas (proxy +0x78, head +0x7C; nó: next +0, prev +4, widget* +8) | BDDD1F/BDDD30; ao vivo 8 camadas: `$laySystem, layLogin, laySelectChar, layCreateChar, layCreateChar1, layCreateChar2, layWorld, layTop` |
| `0x12CE3D8` | widget com FOCO (`IsFocus` BE22F0 compara `ecx` com ele) | BE22F0; ao vivo = `layWorld.frmDialogerEx` com o diálogo aberto |
| `0x12CE3DC` | widget CAPTURADO pelo mouse (`IsCaptured`) | BE22C0 |
| `0x12CE3E0` | widget sob o mouse (`IsHovered`) | BE22D0 |
| `0x12CE3E4` | widget arrastado (`IsDraged`) | BE22E0 |
| `0x12CE3E8` | widget com entrada de teclado (`IsKeyInput`) | BE22B0 |
| `0x12CE330` | ponteiro lido em BF6F75 (outro contexto de UI) | só leitura de código; ao vivo 0x53E5F98 |
| mgr `+0x6C/+0x70/+0x74/+0x8C` | contêineres (z-order / pilha modal): `ShowModal` BE34E0 faz `BD0060` (push em +0x6C) e BD3850 | INFERIDO o papel; layout do contêiner igual ao dos filhos |

## 2. Layout do widget (EvUiWidget e filhos) — OBSERVADO

- `+0x00` vtable. Tipos vistos ao vivo: Form `0xF33CC4`, Label `0xF33B34`, Button `0xF336C4`,
  EditBox `0xF2F614`, CheckButton `0xF2FD54`, Widget base `0xF2DD5C`, Layer `0xF32D1C`.
- `+0x1F4` -> contêiner de filhos; a lista de filhos fica em `contêiner+0x14` (head) e o nó é
  `{next, prev, widget*}` (C5DB90, BE1060 = `mov ecx,[ecx+0x1F4]; jmp C5DB90`). Confirmado ao vivo (11.083 widgets andados).
- `+0x1F8` pai. `+0x204` tipo (Layer 3, Form 6, Label 4, Button 5, EditBox 7, CheckButton 14, Widget 2).
- `+0x20C` nome do layout (std::string MSVC: buf/ptr em +0x20C, `size` +0x21C, `cap` +0x220; cap<16 = inline).
  Um filho se chama "layWorld.frmDialogerEx.btClose" (o nome do pai vai junto); o resolvedor compara cada
  token do caminho com o nome inteiro.
- `+0x228` segundo nome (ponteiro, "layWorld_frmDialogerEx": o nome de script).
- `+0x240` flags (dword). **bit0 = visível, bit7 (0x80) = habilitado.** Show (BE3280) faz
  `or [esi+0x240],1`; Hide (BE3300) faz `and ...,0xFFFFFFFE`.
- `getVisible` Lua (string F2E288) -> **`0xBE3790`**: percorre o widget e os pais (`+0x1F8`), exige bit0 em TODOS.
  `getEnable` -> `0xBE3760`: exige bit7 em todos. Esta é a definição exata de "janela aberta".
- `+0x27C..+0x288` retângulo, `+0x33C` relógio de desenho (já usado pelo bot).
- Texto base (`getText` -> vtable[0x80/4], BEEC90): copia std::string em `widget+0x20`
  (buf +0x24, size +0x34, cap +0x38). INFERIDO que serve a Label/Button; não conferido ao vivo.

### Valores de flags vistos ao vivo
`0x4187` form visível e habilitado (frmDialogerEx, frmMapEx, frmSelfEx); `0x187` form visível;
`0x87`/`0x81`/`0x4081` filhos/rótulos visíveis. O bot usa `0x4187`=16775/`0x4186`=16774 em
`CHAIN_DIALOG ...+0x240`: é exatamente este dword do `frmDialogerEx` (bit0 = aberto).

## 3. Por que "leituras de UI não respondem" — achado

1. OBSERVADO: bit0 de `+0x240` é o flag que o próprio jogo usa em `getVisible`. O
   `docs/PONTEIROS.md` int-26 marca "bit0 pisca" como reprovado; isso contradiz a desmontagem e o
   `dialog_open` do próprio bot (que lê o MESMO dword do `frmDialogerEx`). INFERIDO: a medição antiga
   leu um objeto de nome duplicado/obsoleto (há ~7.400 objetos e o scan por nome acha cópias) ou
   leu só o bit da janela sem os pais; o `getVisible` real exige a cadeia toda.
2. OBSERVADO: `+0x33C` (relógio) existe só em Form; o bot precisava varrer o heap (1,5-3 s) para achar
   o objeto. **Não precisa**: a árvore parte de um endereço fixo (`0x12CE2E0`), sem ASLR.
3. OBSERVADO: `0x12CE3D8` é FOCO, não "janela de cima" (o bot já descobriu isso).

## 4. Resolução sem varrer o heap (principal ganho) — OBSERVADO ao vivo

`ui_live.py` andou 11.083 widgets só com ponteiros: `[0x12CE2E0+0x7C]` -> camadas -> `[w+0x1F4]+0x14` -> filhos.
Para uma janela conhecida bastam ~8 leituras de camada + a lista de filhos de `layWorld` (centenas) +
1 leitura de flags: ordem de milissegundos, contra 1,5-3 s do scan. Não precisa de cache por (pid,hwnd),
e o objeto de janela que "nasce só quando aparece" (caixa do item precioso) passa a ser achado na lista.

Visíveis (efetivo) vistos neste cliente: `$laySystem`, `layWorld`, frmMapEx, frmMiniMapEx, lbTrackTaskEx,
**frmDialogerEx**, frmChatChannelMain/Page1/3..7, frmSelfEx, etc. Lista completa em `dados/ui_live_61184.txt`.

## 5. Texto do diálogo de NPC legível — PARCIAL (observado ao vivo)

`layWorld.frmDialogerEx.edtdialogerTest` (EditBox) guarda o texto do NPC como RichText:
- lista de linhas em `edit+0x454` (proxy) / `edit+0x458` (head), nó `{next, prev, SLine inline}`;
  SLine vtable `0xEB7700` (`EvUiRichText::SLine`) em `nó+8`.
- cada SLine: `+0x8 (de SLine)` head da lista de itens, `+0xC` contagem; item vtable `0xEB76B8`
  (`EvUiRichText::SItem`) em `nó+8`; a linha traz um retângulo (x0,y0,x1,y1) em `SLine+0x20..`.
- OBSERVADO: item com std::string em `item+0x10` (ponteiro), `size` em `item+0x20`, `cap` em
  `item+0x24` — leu "The master is having a rest.  Those who " e "has no relative can't bother him. ",
  "later again." (texto de NPC sem link). A ordem de leitura = ordem do y do retângulo.
- EM ABERTO: itens de link/hiperlink ("perlink" aparece nos nomes) têm outro layout; o item 0 da
  1ª linha tem size 0 mas ponteiro com texto (talvez 2 strings). `GetText` completo do EditBox é
  `C1AA80` (percorre a lista em `+0x454/+0x458`); decompilar para o layout exato.
- `lbdialogerNpcName` (Label) deve dar o nome do NPC pelo texto base (+0x24), INFERIDO, não lido ainda.

## 6. API Lua de widget (registro BF3476..BF3C04) — OBSERVADO

Lista completa em `ui_lua_reg.py BF3000 BF3F00`: Show/Hide/ShowDirect/HideDirect/ShowModal/ShowAndFocus/Close/Refresh,
SetFocus, getEnable, getVisible, IsFocus/IsHovered/IsCaptured/IsDraged/IsKeyInput, MoveTo/SetSize/MoveSize,
`MockOnLClick`/`MockOnRClick` (BE3090/BE2F90: vtable `+0xF8`/`+0x...` — dispara o evento de clique do widget),
`getText`/`SetText`, `getShortName`, `Delete`, `IsContain`. Seis classes registram o mesmo bloco
(BF3xxx, C0Bxxx, C14xxx, C27xxx, C3Axxx, C3Axxx). `uiMessageBox` e `uiGetglobal` em BFAD98/BFAF79.

## 7. Caixa de mensagem (EvUiMessageBox) — EM ABERTO

Vtable `0xF30394`, 8 virtuais; construtor em `C593BD`/`C5A191`. O FaustoBot lê `[0x012DB924]+0x100`
como "caixa de confirmação aberta" (não verificado aqui). Não achei o ponteiro global dela com
a desmontagem curta; pedir ao Ghidra o construtor `C59370` (ver abaixo).

## 8. Login / fila / seleção de personagem — OBSERVADO só a estrutura

As camadas `layLogin`, `laySelectChar`, `layCreateChar*` existem sempre (lista de camadas). Em mundo,
`layLogin` e `laySelectChar` têm flags sem bit0 efetivo. Logo "qual tela está ativa" = qual camada tem
bit0 em `+0x240` (layWorld visível no mundo). NÃO medido em cliente na tela de login (todos os clientes
vivos estavam no mundo). A fila (queue_text) e o modal do login continuam como estão no bot.

## Em aberto
- bit0 em transição (o "pisca" citado): amostrar o mesmo form várias vezes durante abrir/fechar.
- Layout dos itens de link e campo `size` do item 0.
- Caixa de mensagem (EvUiMessageBox) e o botão OK/Cancelar.
- Menu de morte/reviver, loja/venda: usar o mesmo resolvedor por nome (`layWorld.frmNpcShopEx`...).
