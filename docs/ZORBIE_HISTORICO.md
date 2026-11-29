# Zorbié no PortBridge: tudo o que foi feito

Registro do trabalho com o Zorbié 1.5.1 (The Game Atelier, 2013) neste projeto, de
15 a 22 de novembro de 2026: da desmontagem do IPA ao jogo rodando no Android, com
todas as correções, ferramentas, testes e documentos.

## O jogo

| Item | Valor |
|---|---|
| Edição | **Zorbié FREE 1.5.1** (`com.gameatelier.zorbie`), versão gratuita com compra dentro do app |
| Engine | Clickteam Fusion / MMF2, runtime iOS |
| Executável | Mach-O armv7 + armv7s, 32 bits, sem a criptografia FairPlay |
| Dados | `Application.cci`, 26,8 MB: 11 frames, 697 objetos, 2.791 imagens, 169 sons, 22.892 grupos de eventos |
| Tela original | 320×480 retrato, 60 quadros/s (layout 320×568 no iPhone 5) |

## Linha do tempo

### 1. Desmontagem do IPA (16/11)

- Leitor de IPA (junta arquivos em partes, lê o `Info.plist` e **remove os dados do
  comprador** do `iTunesMetadata.plist`).
- Leitor de Mach-O (fatias, arquiteturas, FairPlay, frameworks, classes Objective-C) e
  detecção da engine.
- Leitor completo do formato Clickteam `.cci`: cabeçalho, extensões, objetos com
  animações, frames, camadas, instâncias, eventos com inventário de condições, ações e
  expressões, imagens iOS (5 formatos de pixel), sons e fontes.
- Decodificação dos movimentos, incluindo as extensões `clickteam-vector`, `pinball` e
  `clickteam-simple_ellipse`.
- Extração do jogo em formatos abertos e relatório de portabilidade.
- Especificação do formato em [FORMATO_CLICKTEAM_IOS.md](FORMATO_CLICKTEAM_IOS.md).

### 2. Player próprio e conversor de IPA para APK (16/11)

- **PortBridge Player** em C++17 com SDL2: interpreta o `Application.cci` direto no
  aparelho, sem gerar código para compilar. O mesmo código roda no Android, Linux,
  Windows e macOS.
- Runtime: frames, camadas, paralaxe, câmera, animações, colisão por máscara,
  interpretador de eventos com grupos e seleção de instâncias, expressões, movimentos,
  save em INI, extensões do iOS substituídas, mixer de áudio por canais.
- **Conversor**: gera um APK independente por jogo (ícone, nome, versão e pacote do
  jogo), com bibliotecas de 64 bits alinhadas a 16 KB e assinatura própria. Roda no
  próprio Android e no computador (`portbridge-converter.jar`).

### 3. A partida começar (16/11)

Primeiro teste num aparelho real (Galaxy S23 Ultra): o jogo parava em "STAGE / Now
Zorbing…". Correções:

- ativar e desativar grupo pela posição do parâmetro + ponteiro, não pelo id (os
  comportamentos dos objetos reaproveitam ids, e um deles desligava o grupo `system`);
- animação finita terminada deixa de "tocar" (a recarga do machado nunca zerava);
- objeto criado relativo a outro nasce na camada do pai (logo TOUCHPAD e placar);
- área visível pela proporção da tela: num celular comprido o jogo usa o layout de
  iPhone 5 com o painel TOUCHPAD.

Documentado em [ZORBIE_RECEITA.md](ZORBIE_RECEITA.md).

### 4. Tela cheia e nitidez (16/11)

- Sem faixas pretas: o jogo fica centralizado sem deformar e as sobras continuam as
  cores da borda, escurecendo até a beira da tela. O toque vale também nas faixas.
- Paralaxe medida a partir da rolagem do início do frame (o fundo ficava 32 px
  deslocado).
- Jogo desenhado em escala inteira e reduzido para a tela, sem moiré nas listras da
  introdução.

### 5. 60 quadros/s, calor e toque (17/11)

- O jogo só redesenha quando avança um passo (antes, a cada v-sync: 120 vezes por
  segundo numa tela de 120 Hz) e pede a tela a 60 Hz. Memória medida: ~200 MB, estável.
- Toques curtos não se perdem mais: o "dedo apertado" vale por pelo menos um passo.
- Toques sem lote por quadro (Android 11+) e folga de 1/4 de passo no ritmo.
- **Ajuste só do Zorbié** (pedido em 17/11, entregue na 0.4.6): personagem segue o
  dedo e a carga do machado 1,6× mais rápidos (`--no-tweaks` desliga).

### 6. Auditoria completa: versão 0.4.6 (21/11)

Leitura de todos os eventos e 3 rodadas de 10 minutos de jogo automático com relatório.

| # | Problema | Correção |
|---|---|---|
| 1 | loja e menus presos | condição negada sem instâncias é verdadeira |
| 2 | travadas de 40 a 70 ms ao trocar a música | músicas decodificadas numa thread |
| 3 | pequenas travadas ao gravar o save | gravação no fim do passo, ao sair e ao ir para o segundo plano |
| 4 | engasgo na primeira aparição de cada objeto | pré-carga gradual das imagens |
| 5 | textos ausentes | objetos Text e contadores de texto (Liberation Sans embutida) |
| 6 | barra do Super Zorbié invisível | contadores de barra com degradê |
| 7 | cor das barras não mudava | ações de cor implementadas |
| 8 | barras e textos fora do lugar | âncora por tipo de contador |
| 9 | painel da pausa não sumia e se acumulava; botão de voltar ao título não funcionava | sair da pausa gera "aplicação retomada" |
| 10 | partida continuava ao voltar de outro app | abre a pausa, como no iPhone |
| 11 | "0" vermelho no canto da introdução | objeto inteiro fora do frame não é desenhado |
| 12 | barras da loja todas na primeira linha | pareamento de instâncias do Clickteam |

Medições: passos acima de 8 ms caíram de ~70 ms para no máximo 11,9 ms; decodificação
de som no passo do jogo, de 141 ms para 6 ms; pico de objetos, de 732 para ~110.

### 7. Fase bônus, tela de compra e modo desenvolvedor: versão 0.4.7 (22/11)

| # | Problema relatado ou achado | Causa | Correção |
|---|---|---|---|
| 13 | fim da fase bônus: céu azul com faixa branca e o Zorbié parado no alto, depois caindo para sempre | "mudar o cronômetro" não tinha efeito; a sequência do bônus disparava toda junto | o cronômetro passa a valer |
| 14 | "Buy full game!" preso em "Please wait" | a versão gratuita pede a compra à loja da Apple, que não existe no Android | a loja responde "compra falhou": aparece "Payment failed" e o botão de voltar; nada é desbloqueado |
| 15 | sprite gigante girando no laser dos chefes | escala negativa crescia de novo | escala negativa vira 0, como no Clickteam |

Para checar a física do pulo do bônus, a rotina do movimento vetorial foi lida no
próprio executável iOS do jogo (velocidade e gravidade por passo).

**Modo desenvolvedor** (`--dev`): confere o jogo a cada passo (objeto sem imagem,
animação, quadro ou movimento inexistente, NaN, escala exagerada, objeto perdido longe
do frame, objetos que se acumulam, divisão por zero, expressões sobre objetos sem
instância) e mostra a cobertura de eventos. Rodado em 3 sessões de 10 minutos, uma por
capítulo com chefe, cenas de história, loja e bônus forçado: nenhuma falha restante do
player; avisos restantes são comportamentos do jogo original.

### 8. Análise e decomposição (21 e 22/11)

- [ZORBIE_ANALISE.md](ZORBIE_ANALISE.md): auditoria, globais, partida, 29 fases,
  chefes por abates, baús, loja e preços, 78 missões, bônus, versão gratuita, save.
- [ZORBIE_DECOMPOSICAO.md](ZORBIE_DECOMPOSICAO.md): arquitetura do jogo, o Zorbié
  (proteção, recarga, multiplicador), o machado (ricochete por zona, combo), as 10
  armas, inimigos, chefes, itens, os bônus A, B e C, o segmento final do Gordolex, o
  efeito de cada melhoria e o que muda na versão completa.
- Correção registrada: **pontos por acerto = combo × multiplicador do Zorbié**, não o
  valor do inimigo.

## Ferramentas criadas

| Ferramenta | Para quê |
|---|---|
| `pbinfo --events N` | eventos de um frame em texto legível |
| `pbinfo --objects [NOME]` | fontes, contadores, textos; flags, valores iniciais, imagem e movimentos de um objeto |
| `pbinfo --instances N`, `--layers`, `--group-pointers` | instâncias, camadas e ponteiros de grupo |
| `--headless --frames N` | roda sem janela |
| `--screen LxA` | simula a tela de um celular |
| `--click`, `--hold`, `--monkey`, `--monkey-all`, `--seed` | toques simulados e jogador automático |
| `--shot-at`, `--shot-every`, `--dump-at` | capturas e estado do jogo num passo |
| `--audit ARQ` | relatório de passos lentos, objetos, decodificação, grupos disparados |
| `--dev` | modo desenvolvedor |
| `--resume-at`, `--set-global`, `--start-frame` | volta do segundo plano, valores globais e frame inicial para testes |
| `PB_TRACE`, `PB_GROUPS`, `PB_HIDE` | rastreio de condições, de grupos e objetos escondidos |

## Versões entregues

| Versão | Data | O que trouxe para o Zorbié |
|---|---|---|
| 0.3.2 | 16/11 | partida começando, layout de tela comprida |
| 0.3.3 | 16/11 | tela cheia sem faixas pretas |
| 0.4.1 | 16/11 | centralizado e nítido |
| 0.4.3 | 17/11 | menos calor, 60 Hz |
| 0.4.4 | 17/11 | toque mais responsivo |
| 0.4.6 | 21/11 | auditoria: travadas, textos, pausa, loja; ajuste de velocidade e carga |
| 0.4.7 | 22/11 | fase bônus, tela de compra, laser dos chefes, modo desenvolvedor |

Os APKs do Zorbié usam sempre a mesma assinatura e instalam por cima, mantendo o save.

## Versão completa

O IPA é a edição gratuita. Ela tem a campanha inteira e o bônus A, com limite de 5
melhorias, moedas até 25.000, anúncios e sem os bônus B e C. Foi pedido várias vezes
que o PortBridge liberasse a versão completa, inclusive com um IPA do Internet Archive
descrito como crackeado, que traz o save de um aparelho onde a compra foi feita. Esse
IPA é idêntico ao já usado; a diferença é só a pasta `Container/` com esse save.

O PortBridge não libera a compra: o conversor transforma só o app, e o pedido à loja
responde "compra falhou". O conteúdo pago foi estudado e documentado, sem gerar uma
versão jogável desbloqueada. O caminho para a versão completa é a autorização da
The Game Atelier ou um save da própria compra de quem joga.

## Estado atual

- Zorbié gratuito rodando no Android a 60 quadros/s, em tela cheia, com a jogabilidade
  completa da edição gratuita.
- Sem itens não implementados e sem falhas do player nos testes do modo desenvolvedor.
- Limite dos testes: o jogador automático roda cerca de 23% dos eventos do frame de jogo
  (perde cedo); chefes e capítulos finais foram exercitados por cenários forçados e
  pela leitura dos eventos.
- Todo o código, os documentos e o histórico estão no branch `ccr-c82da4aa-fcqosd`.
