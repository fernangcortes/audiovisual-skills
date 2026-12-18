# Regras de legenda, formatos do YouTube e de cinema

## Parâmetros (referência de streaming)

| Parâmetro | Valor |
|---|---|
| Caracteres por linha | até 42 (contando espaços) |
| Linhas | até 2 |
| Duração | mínimo 5/6 s (20 quadros a 24 fps); máximo 7 s |
| Velocidade de leitura | pt-BR e es: até 17 car./s · en: até 20 car./s (adulto) |
| Intervalo entre legendas | ≥ 2 quadros; se o buraco for < 0,5 s, emende |
| Entrada | junto com a voz, no máximo 1 quadro antes; nunca muito antes |
| Saída | depois do fim da frase, com folga de cerca de 0,35 s, sem passar de 7 s |
| Cortes de cena | não atravessar um corte por poucos quadros: entre ou saia no corte |

**Quebra de linha:** quebre depois de pontuação ou entre orações. Nunca separe artigo e substantivo, preposição e complemento, verbo auxiliar e principal, ou nome próprio composto. Se as duas linhas cabem, prefira a de cima mais curta (formato de pirâmide) ou linhas equilibradas.

**Diálogo:** quando duas pessoas falam na mesma legenda, cada linha começa com travessão. Em português e inglês, usa-se "- " com espaço; em espanhol, "-" colado ao texto.

**Números:** pt "3.300" e "56,5"; en "3,300" e "56.5"; es "3300" (4 dígitos sem separador) e "56,5".

## CC (closed caption)

- `[Nome]` quando quem fala está fora de quadro ou não é óbvio; não repita em legendas seguidas da mesma pessoa.
- Sons que contam a história: `[música]`, `[explosão]`, `[risos]`, `[Voz no rádio]`. Use minúsculas para sons e o nome como aparece nos créditos.
- Só marque o que se tem certeza de que existe no áudio. Pergunte ao usuário quando não der para confirmar.

## YouTube

- **Formatos aceitos:** SRT, VTT, SBV, SRV3/YTT e outros. Tudo vai em Studio → Conteúdo → vídeo → Legendas → Adicionar idioma → Adicionar → Enviar arquivo → **Com sincronização**. Dá para fazer isso antes de uma estreia agendada.
- **SRT/VTT:** aparecem no estilo padrão do player (branco sobre tarja preta, embaixo no centro). Aceitam só `<i>`, `<b>` e `<u>`.
- **SRV3 (formato "timedtext format 3"):** é o formato interno do YouTube. Permite posição (`<wp ap ah av>`), cor, fonte, tarja, contorno (`<pen>`) e alinhamento (`<ws>`). Não é documentado oficialmente. Funciona plenamente no navegador do computador; em celulares, TVs e apps pode cair no estilo padrão, que continua legível.
  - `ap`: ponto de ancoragem (7 = centro de baixo, 1 = centro de cima). `ah`/`av`: posição horizontal e vertical em %.
  - `pen`: `fc` cor da letra, `fo` opacidade (0–254), `bc`/`bo` cor e opacidade da tarja, `et` tipo de borda (3 = contorno), `ec` cor da borda.
- **O espectador manda:** as configurações de legenda do player (fonte, tamanho, cor, tarja) se sobrepõem ao estilo do arquivo.
- **Uma faixa por idioma** no Studio. Para ter legenda e CC no mesmo idioma, uma delas entra como variante ("Português" sem país, ou outra região). Combine isso com o usuário.
- **Hardcoded** (gravado na imagem) não pode ser desligado pelo espectador. Só faça se pedirem.

## Posição com Libras e GC

A janela de Libras costuma ocupar o canto inferior até perto da metade da altura, e pode mudar de lado ao longo do filme. Com a Libras à direita, centralize a legenda em cerca de 42% da largura; à esquerda, em cerca de 58%; sem janela, em 50%. Enquanto um GC estiver na tela no terço inferior, a legenda vai para o topo (8% da altura). Confira sempre renderizando quadros (`scripts/prints.py`).

## Cinema e DCP

**Cadência.** O DCP roda a 24 fps (ou 25, 48). Um arquivo em 23,976 vira DCP a 24 fps acelerado em 0,1%: cada quadro é exibido 1/24 s, e um curta de 18 min fica cerca de 1 s mais curto. A legenda precisa acompanhar **por quadro**, não por relógio: o quadro n do vídeo é o quadro n do DCP. `dcp.py` faz isso (tempo no DCP = quadro ÷ 24). Uma legenda em tempo de relógio de 23,976 aplicada sem ajuste a um DCP de 24 vai atrasando até cerca de 1 s no fim.

**Formatos que `dcp.py` gera:**

| Arquivo | Uso |
|---|---|
| `_DCP24.srt` | SRT já no tempo do DCP. O mais simples de importar no DCP-o-matic |
| `_SMPTE.xml` | SMPTE ST 428-7, tempo em `HH:MM:SS:QQ` (quadros, EditRate 24). Padrão atual de DCP |
| `_Interop.xml` | CineCanvas (Interop), tempo em `HH:MM:SS:ttt` (ticks de 4 ms). Para servidores antigos |

No DCP-o-matic: adicione o arquivo como conteúdo, confira se a legenda está marcada para uso e para ser gravada (legenda aberta ou fechada, conforme a versão do DCP), e confira no preview a sincronia da **primeira e da última** fala. Se importar o SRT de 23,976 em vez do `_DCP24`, ajuste a cadência do conteúdo de legenda na aba de tempo para 23,976. Fonte, tamanho e posição podem ser definidos no próprio DCP-o-matic; os XML trazem branco com contorno preto, 42 pt, base a 8% da altura.

**Versões.** Para festival e exibição pública o comum é: DCP sem legenda ou com legenda no idioma do país; versões legendadas em inglês (e espanhol na América Latina); e uma versão acessível com LSE. Editais com recurso público costumam exigir LSE, audiodescrição e Libras: pergunte o que o edital pede.

**LSE (legenda para surdos e ensurdecidos):** é o CC do cinema. Identificação de falante entre colchetes quando não é óbvio quem fala, sons que contam a história entre colchetes, música com ♪ e identificação (título e intérprete). Letra de música só com o texto fornecido pelo usuário (licença da música).

**Na tela.** Embaixo, centralizado, até 2 linhas e 42 caracteres (alguns distribuidores pedem 40). Cartela de título e letreiros que a história precisa ganham legenda nas traduções; créditos, não. Quando há texto na tela no terço inferior, a legenda sobe para o topo.

**Arquivo para festival.** Plataformas de festival e de seleção pedem SRT na cadência do arquivo enviado (o `arquivo_23976/`). Mande o SRT junto do vídeo com o mesmo nome-base e o código do idioma.
