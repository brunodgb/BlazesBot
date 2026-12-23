# Cobertura da engenharia reversa (gerado por scripts/cobertura.py)

Cada linha e contagem sobre os arquivos, nao opiniao. `client.exe` 6403.

| area | o que | feito | total | % | falta |
|---|---|---|---|---|---|
| funcoes | decompiladas (C) | 66721 | 66725 | 100.0% | 00613970, 00668680, 00668C70, 00668C80 |
| funcoes | com subsistema atribuido | 60945 | 66725 | 91.3% |  |
| funcoes | do JOGO com corpo, lidas e descritas uma a uma | 4905 | 19880 | 24.7% |  |
| funcoes | lotes de leitura completos | 26 | 96 | 27.1% |  |
| funcoes | nome com evidencia (alta/media, mapa ou leitura) | 24847 | 66725 | 37.2% | resto: biblioteca, motor grafico e funcoes minimas |
| data.evp | entradas inventariadas | 34356 | 34356 | 100.0% |  |
| data.evp | tipos de arquivo com formato entendido | 18 | 19 | 94.7% | mapa-camada |
| lua | scripts descompilados | 489 | 489 | 100.0% |  |
| lua | funcoes ui* com ficha em docs/LUA-FUNCOES.md | 1044 | 1045 | 99.9% | uiGlobal_ItemSetSuitJuju |
| combate | expressoes CExpr citadas em relatorio | 383 | 390 | 98.2% |  |
| classes | RTTI ligadas a funcoes | 1417 | 1421 | 99.7% |  |
| rede | mensagens catalogadas com nome | 749 | 749 | 100.0% |  |
| rede | mensagens com id | 749 | 749 | 100.0% | id de fio real so ao vivo |
| tabelas | tabelas do jogo decodificadas | 48 | 54 | 88.9% | 6 CSV nao existem no pacote |
| docs | relatorios publicados em docs/cliente | 34 | 39 | 87.2% | COBERTURA.md, combate.md, formatos.md, lua_scripts.md, motor_bibliotecas.md |
| docs | publicados e iguais ao original | 34 | 39 | 87.2% |  |
