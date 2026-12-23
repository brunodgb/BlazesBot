# Formatos de arquivo do data.evp

Trabalho estático sobre client.exe 6403. "ok" quer dizer que o leitor consome o arquivo inteiro, sem sobra, em todos os arquivos do tipo. Consumo total prova os tamanhos e a ordem dos campos, não o significado deles.

Leitores em `scripts\fmt_*.py` (`py -3 scripts\fmt_<nome>.py`). A especificação campo a campo completa é a função de cada leitor. Abaixo vai o resumo na mesma ordem.

Notação: `u8`, `u16`, `u32`, `f32`; `vec3` = 3 f32; `str` = u32 tamanho + bytes; `lista X` = u32 n + n × X; `t` = terminador (u8 1 encerra, u8 0 anuncia extensão). Campo lido como `u32` ou `I` é "4 bytes crus": alguns são f32.

## Placar

| categoria | arquivos | resultado | leitor | saída |
|---|---|---|---|---|
| dat-ui (`ui\*.dat`) | 170 | 170 | fmt_dat.py | dados\pacote\ui_layout\ |
| dat-caminho | 8 | 8 | fmt_path.py | dados\pacote\path\ |
| cena (`.snw`) | 48 | 48 | fmt_snw.py | dados\pacote\snw\ |
| mapa-camada (`.blc`) | 490 | **483** | fmt_blc.py | dados\pacote\blc_objetos.tsv |
| dat (misc) | 2 | 2 | fmt_misc.py | dados\pacote\misc\ |
| modelo-material (`.evm`) | 165 | 165 | fmt_evm.py | dados\pacote\evm\ |
| modelo-pele (`.evs`) | 1480 | 1480 | fmt_evs.py | dados\pacote\evs_resumo.tsv |
| modelo-ator (`.eva`) | 9667 | 9667 | fmt_eva.py | dados\pacote\eva_resumo.tsv |

## dat-ui: layout das janelas

Carregador: `vpXmlDoc` 0x00C87C40, decifra em 0x00CFE5C0/0x00CFFA00, lê em 0x00CFA4E0 e 0x00CFA200.

- Arquivo: f32 1.0 + AES-128-CBC (chave `cl@oad#toa$dplus`, IV zero, PKCS7). OBSERVADO.
- Claro: str `XmlData`, f32 1.0, u8 1, u8 tipo da raiz, nó, u8 6.
- Nó: nome (str literal se tipo 2; senão u32 no dicionário do exe, ponteiros em 0x01046078, 255 nomes), u32 n, n × (u32 nome, str), filho (u8 0, ou u8 2 + u8 tipo + nó), irmão (u8 0, ou u8 4 + u8 tipo + nó).
- String: terminada pelo byte com o bit alto, varint base 128 (0x00A3DB90).
- Id de nome 0 sai como `_SEM_NOME` (DESCONHECIDO o que o jogo faz).

Onde achar cada coisa nos JSON (um por tela):

| pedido | onde está |
|---|---|
| nome do controle | atributo `Name` |
| tipo | `tag` (Form, Label, Button, EditBox...) |
| posição e tamanho | atributo `Location` = "x,y,largura,altura" (INFERIDO pelos valores); há também `Size`, `Position`, `Offset` |
| evento | atributos ou nós `OnLClick`, `OnShow`, `OnLoad` e demais `On*` |
| script da tela | nó `Script`, atributo `file` |
| herança de estilo | atributo `Inherit` |

`_controles.tsv` junta tudo (tela, caminho, tipo, atributos, texto; 24135 nós). `_dicionario.tsv` lista os 255 nomes.

## dat-caminho

- `path.dat`, classe `EvPathNodeSet`, carregador `vf2` **0x00AA9E00** (vtable 0x00F19784). Leitor: `pacote_path.ler`. Campos: cabeçalho de classe, u32 versão (2), u32 DIM, u32 NOS, NOS × nó (u32 id, i32 x, i32 y, u32 tipo, lista u32 vizinhos), matriz DIM×DIM de u16 (0xFFFF = sem rota).
- `maps\sfb055\paths.dat`: str `path`, u16 2, u16 1, registros até o fim: str nome, n, n × (vec3, vec3, f32, u16), str vazia (strings em varint). Nenhum carregador achado no exe; significado INFERIDO.

## cena (.snw)

`BlsSceneDoc::LoadSceneFile` 0x00AC2750 → 0x00AC1E50. u32 0x002DDFC3, blocos {u16 id, u32 tamanho}, u32 0x002DDFC3.

- 0x101 (0x00AC23D0, 0x00AC2B40): u32 versão (0x506), u32 largura, u32 altura (ambos & 0xFFF), u32 n_blocos, u32, u32, nome[20], u32 cor ambiente, vec3, vec3, 5 f32, str céu ×2, u32 ×3, vec3, 16 bytes que o jogo pula.
- 0x102 (0x00AC2D00): u8 versão, lista (u32 id, str ×3, 5 u32, 9 f32), u32 próximo id; u8 versão da água, lista (u8 índice, str ×3, 5 u32, 9 f32, u8 se versão > 1, 2 f32 se versão > 3).
- 0x103 (0x00AC2610, 0x00AC1A30): n_blocos × (u32 x, u32 y, nome[20] ×6, u8).
- 0x104 (0x00AC2D70): sub-bloco 1: u8 versão, nó raiz, u32, u32. Sub-bloco 2: u8, lista (u32 id, str, 23 f32), u32.
- Nó (0x00ACE9E0): u32 id, str nome, u16 n_objetos, u16 n_filhos (versão ≤ 4: u16 filhos, str nome, u16 objetos); filhos = (str rótulo, nó); objetos = (str rótulo, str tipo, objeto).
- Objeto (0x00ACCC40): u32 id, str nome, str arquivo, flags (3 bytes se versão ≥ 4, 2 se 2, 1 se 1) + 2 bytes, 2 f32 (escala, distância), 6 f32, 2 u32.

Os JSON levam a pasta no nome, porque há cenas com o mesmo nome de arquivo.

## mapa-camada (.blc)

`BlsBlockDocGraph::vf3` 0x00AD8E70. u32 0x001ADFC3, u32 versão, blocos {u16 id, u32 tamanho}, u32 magic. Versões vistas: 0x507 (471), 0x506 (9), 0x606 (7), 0x505 (2), 0x104 (1).

- 0x221: 2 f32 (altura mínima e máxima).
- 0x222 (0x00AD7EC0): 3 fluxos para 16641 (129×129) vértices, de 2, 8 e 8 bytes.
  - versão ≥ 0x507: u32 n + zlib de n-0x87, n-0xBD e n-0x44 bytes (os três descontos, medidos nos 471 arquivos 0x507) → RLE.
  - versão < 0x507: u32 n + n bytes de RLE, sem zlib.
- 0x225 (0x00AD8500): 3 planos 512×512. Versão ≥ 0x507: u32 n + zlib de n-0x49 → RLE de byte; senão RLE direto.
- 0x223 (0x00AD89C0): 8 u32, índices de textura (0x10000000 = marca).
- 0x224 (0x00AD8AF0): u8 1, u32 próximo id, lista de objetos, 256 células (f32 x, f32 y, u8, u16 flags, u16 se flags & 1, 3 bytes, lista u32 de ids).
- RLE: byte c; se c & 0x80, repete a unidade (c & 0x7F)+1 vezes; senão copia c+1 unidades.
- Objeto: u16 classe (2×), u32 id, corpo: 0x191 vazio; 0x196 modelo (16 f32, u32 modelo, u16, lista de 4 bytes); 0x199 luz (vec3 + 0x5C bytes); 0x19B som (vec3, str, u8, u8).

**Aberto:** 7 arquivos de `sfb055`, versão 0x606. O código de 0x00AD7EC0 trata qualquer versão ≥ 0x507 do mesmo jeito (u32 n + zlib), mas o bloco 0x222 desses arquivos não tem essa forma: começa com os u16 512 e 512 (6 casos) ou 504 e 504 (1). INFERIDO: este cliente não consegue carregar esses 7. Não testado em jogo.

## dat (misc)

- `misc\virtual_key.dat`: `NOME 0xNN` por linha (`%s %x`, 0x0078E340).
- `misc\default_key_setting.dat`: `$id [tecla comando()]`; `#` desliga a linha (0x00790360).

## Objetos do motor Ev (.evm, .evs, .eva)

- Objeto: u16 0, u8 tamanho, nome da classe, corpo (`ReadObject` 0x00A3FBD0, tag 0x00A2D1D0).
- `base` = `EV_ObjectData` 0x00B60F50: u32 -1 (sem dicionário), t.

### .evm (`fmt_evm.py`)

- `EV_MaterialLib` 0x00B71680: base, lista de objetos, t.
- `EV_MtlStandard` 0x00B76620: base, str nome, u8, str ×3, u8 ×3, chave de cor, animação de chaves de cor, u8 ×6, str ×3, u8, str, u32, str ×3, u8, u32, str, str, u8, t (0: str, vec3, t).
- Chave de cor 0x00B6C3F0: u32, 4 × vec4, u32, 10 × vec3, t.
- `EV_MtlBlend` 0x00B76890: base, str, u8, str ×3, u8, u32, (5 u8, u32, str, t), chave de mistura, animação de chaves de mistura, u8 ×4, u32 ×3, str ×3, t.
- Chave de mistura 0x00B6D750/0x00B6D810: u32, 4 × vec4, u32, t, 3 × (u32, vec3 ×3, t), u32, t.
- Animação: u32, u32, lista (u32 tempo, chave, t), t.

### .evs (`fmt_evs.py`)

- `EV_Skin` 0x00B7CC00: base, str, u8, lista de submalhas (str, str, lista u16 índices, t), objeto `EV_MaterialLib`, u8, u8, t (0: u32 tipo, t).
- `EV_SkelSkin` 0x00B7CF60: `EV_Skin`, vértices, t.
- Tipo 0xB (os 1480 arquivos), 0x00B8DC70: u32 descartado, u32 n com XOR, n × (vec3, lista de pesos, 2 f32, t). Peso: u8 osso, f32, vec3, vec3, t.
- Chave do XOR: bytes 6..9 de `MD5(0x00F2A770, 20) xor MD5(0x00F2A758, 20)`. Só a contagem é cifrada.

### .eva (`fmt_eva.py`)

`EV_Actor`: u32 versão 200 (0x00B7F630 → 0x00B72F20), base, u32 tipo 0xB (0x00B8E250), depois:

1. u32, u32, f32, u8 ×3, f32; vec3, vec3; u8, u32.
2. lista de objetos (efeitos).
3. lista de animações (0x00B7D410): str, str, u32, u32, lista (str, str, u32, t), t.
4. lista de trilhas (0x00B7CB90): str, str, u8 tipo, lista de matrizes 48 B se tipo 1, lista (u16, lista de 3 u16), t.
5. u32 n com XOR (bytes 0..3 de `MD5(0x00F2A7B4, 20) xor MD5(0x00F2A79C, 20)`), n peles: u8 tipo (0x00B8DB80) + corpo.
6. lista de 6 f32; lista de str; str, str; t.

Peles: 1 `EV_VaSkin` 0x00B7CCF0 (EV_Skin, u8, u8, lista 32 B, lista de quadros, vetores se u_a4, u8, t extensão); 2 `EV_SkelSkin`; 3 `EV_SkinSpec` 0x00B7D8B0 (EV_Skin, u32, u32, lista vec3, t).

Efeitos: Emitter 0x00B73020, Ribbon 0x00B7B470, DynRibbon 0x00B72BE0, Blur 0x00B72DD0, Projector 0x00B75040, FFBomb 0x00B5E5B0, FFVortex 0x00B5FE70. Os campos de cada um estão nas funções `emissor`, `fita`, `fita_dinamica`, `borrao`, `projetor` e `forca`.

## O que continua sem saber

- `.blc` versão 0x606 (7 arquivos).
- Carregador de `paths.dat`.
- O significado da maioria dos campos de `.evm`, `.evs`, `.eva` e `.snw`: nos leitores aparecem como `uXX` (deslocamento no objeto). "trilhas", "par" (provável UV) e "quadros" são nomes INFERIDOS.
- Ramos sem arquivo para testar: ator versão 100, pele `.evs` tipo 0, dicionário de propriedades em `EV_ObjectData`.
