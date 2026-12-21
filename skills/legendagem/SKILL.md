---
name: legendagem
description: Produz legendas profissionais a partir do arquivo de vídeo, para qualquer destino (YouTube e redes, cinema, festival e DCP, arquivo para plataforma ou TV), de documentário, ficção, entrevista ou aula. Inclui transcrição revisada (nomes próprios conferidos contra créditos, roteiro e GCs com um vocabulário do filme; cruzada com roteiro e decupagem quando é ficção), sincronia conferida na onda de áudio e nos cortes de cena e auditada legenda a legenda, regras de legibilidade (42 caracteres, 2 linhas, até 17 car./s), versão para surdos (CC/LSE) com falantes e sons, traduções adaptadas (ex.: inglês e espanhol), formatos de cinema (SRT retemporizado para 24 fps, XML SMPTE e Interop para DCP-o-matic), SRV3 com posição que desvia de Libras e GCs para YouTube, lista de revisão e PDF ilustrado de apresentação. Use sempre que o usuário pedir legenda, closed caption, CC, LSE, legenda para DCP ou festival, transcrição sincronizada, SRT/VTT/SRV3, tradução de legenda ou "legendar" um vídeo, filme, curta, documentário ou entrevista, mesmo que não diga YouTube, e também para revisar legendas geradas automaticamente que estão adiantadas, truncadas ou mal quebradas.
---

# Legendagem (YouTube, cinema e outros destinos)

Leva um vídeo até legendas prontas para o destino (YouTube Studio, arquivo de festival, DCP, SRT/VTT para qualquer plataforma), mais uma lista de revisão e, se pedirem, um documento que explica as escolhas. O padrão de qualidade é o de legenda de cinema ou streaming, não o de legenda automática. Isso significa: a legenda não entra antes da fala, não some no meio da frase, não pisca na troca de plano, quebra a linha onde a frase respira e não cobre o intérprete de Libras nem o GC.

Esta skill não depende de um agente específico: as instruções servem para qualquer assistente que leia arquivos, rode comandos no terminal e veja imagens. Os scripts ficam em `scripts/` (Python 3 só com biblioteca padrão; ffmpeg no PATH ou na pasta indicada em `FFMPEG_DIR`). Em `assets/` há exemplos fictícios de `config.json`, de `vocabulario.json`, de roteiro e de dois geradores do PDF. As regras técnicas, os formatos do YouTube e os de cinema estão em `references/regras.md`; o vocabulário de nomes e as regras de estilo, em `references/vocabulario.md`; a estrutura do PDF, em `references/relatorio.md`.

O fluxo é o mesmo para todo filme. Onde muda, o passo traz **Ficção** ou **Cinema**:
- **Documentário:** quem fala é gente real, identificada por GC. A transcrição é a fonte do texto, e a fala é limpa com cuidado.
- **Ficção:** há roteiro e personagens, mas os atores improvisam. **A legenda segue o que é dito no filme**; o roteiro serve para entender a história, achar nomes e desempatar trechos confusos, nunca para substituir o áudio.
- **Cinema:** a entrega inclui DCP (24 fps), versão LSE e arquivos para festival. Não há Libras nem GC para desviar: a legenda fica embaixo, no centro.

## 0. Antes de começar: pergunte

Faça as perguntas de uma vez, numa única mensagem (ou com a ferramenta de perguntas do seu agente, se houver), e sugira um padrão para cada uma. Não comece a transcrever antes das respostas sobre destino, tipo e idiomas.

- **Destino e gênero:** YouTube, cinema/festival/DCP ou os dois; documentário ou ficção.
- **Material de apoio:** documentário, peça o assunto, quem fala, créditos, descrição ou glossário (se o vídeo já está no YouTube, peça o link e leia título e descrição). **Ficção**, peça roteiro e decupagem; se não houver, avise que vai deduzir a história e os personagens pelo filme e que as dúvidas viram lista de revisão.
- **Créditos e ficha técnica:** peça sempre. São a fonte mais confiável da grafia dos nomes (acima do roteiro e de listas feitas de memória). Pergunte também se já existe uma lista de nomes que a transcrição costuma errar.
- **Estilo da casa:** números, aspas, "tá" × "está" e o que fazer com fala interrompida. O padrão está em `references/vocabulario.md`, seção 4.
- **Janela de Libras e textos na tela** (GC, cartelas): onde ficam. Peça um print. Em cinema normalmente não há.
- **Tipo:** legenda simples, versão para surdos (CC no YouTube, LSE no cinema, com falantes e sons) ou as duas. Para vídeo com Libras, sugira CC no idioma original. **Cinema** com recurso público costuma exigir LSE: sugira as duas.
- **Grau de fidelidade:** fala limpa (sem hesitações nem muletas, preservando o jeito de falar) ou literal. O padrão é fala limpa, avisando onde houve ajuste. Em ficção, o padrão é mexer o mínimo (veja o passo 3).
- **Idiomas e variantes** das traduções (ex.: inglês dos EUA, espanhol da América Latina).
- **Cinema:** como o DCP vai ser feito (o padrão é DCP-o-matic a 24 fps; arquivo em 23,976 é acelerado e a legenda precisa acompanhar) e se há **título internacional** oficial.
- **Quem sobe os arquivos.** O padrão é você entregar os arquivos e o usuário subir ou montar o DCP. Não mexa no canal.

Para YouTube, explique também o que dá para controlar no visual (seção "YouTube" em `references/regras.md`): SRT não tem estilo; SRV3 tem posição e estilo, mas varia conforme o aparelho; e a configuração do espectador sempre prevalece. Legenda gravada na imagem (hardcoded) só se o usuário pedir.

**Chave da AssemblyAI:** a transcrição usa a API da AssemblyAI. Peça ao usuário para gravar a chave na variável de ambiente `ASSEMBLYAI_API_KEY` (Windows: `setx ASSEMBLYAI_API_KEY "..."`; macOS/Linux: `export ASSEMBLYAI_API_KEY=...` no perfil do shell) e reiniciar o terminal ou o agente. Nunca peça a chave na conversa e nunca imprima o valor dela. `comum.py` lê a chave do ambiente (e, no Windows, também do registro do usuário).

**Roteiro em PDF:** extraia o texto com `pypdfium2` (`pip install pypdfium2`) e salve como `.txt` na pasta de trabalho.

## 1. Preparar

```bash
python scripts/preparar.py "<video>" <pasta_trabalho>
```

Gera, na pasta de trabalho:
- `audio.flac` (mono, 16 kHz), que é o que vai para a transcrição, em vez do vídeo inteiro;
- `cortes.txt`, com os cortes de cena;
- `energia.bin`, o envelope da voz a cada 10 ms;
- `frames/folha_NN.jpg`, com um quadro a cada 4 s e o horário escrito em cada um.

Use uma pasta de trabalho temporária, fora do projeto, e passe o que importa para o projeto no passo 6.

**Leia todas as folhas de frames.** É assim que você:
- entende o filme;
- identifica os entrevistados pelos GCs e créditos;
- mapeia **de que lado está a janela de Libras em cada trecho** (ela pode mudar de lado ou sumir);
- encontra os **GCs** e as **cartelas** (título, letreiros);
- percebe defeitos no vídeo, como um retângulo preto no lugar da Libras. Se achar algum, avise o usuário.

**Ficção:** monte um mapa de personagens pelo figurino e pela aparência ("Caio = cabelo cacheado, bag azul"), cruzando com as cenas do roteiro. Acompanhe trocas de figurino: se dois personagens trocam de roupa no meio do filme, o mapa por cor de camiseta inverte. Anote o mapa no topo do roteiro da legenda.

Para o horário exato de um GC ou de uma ação (alguém batendo no rádio, um objeto que aparece em cena), gere uma folha de quadros a cada 1 s ou 0,5 s com o mesmo `ffmpeg ... tile=` de `preparar.py`.

## 2. Transcrever e conferir

Antes de transcrever, monte `vocabulario.json` (formato em `assets/exemplo_vocabulario.json`, regras em `references/vocabulario.md`):
- nomes com a grafia dos créditos;
- personagens, lugares e gírias do roteiro;
- siglas e instituições;
- formas erradas já conhecidas (`soa_como`);
- palavras que não podem ser trocadas (`nunca_trocar`).

```bash
python scripts/transcrever.py <pasta> pt vocabulario.json
```

(Também aceita termos separados por vírgula, como antes.) O script manda o vocabulário à AssemblyAI e **diz qual forma foi aceita**. Se aparecer `sem vocabulário` ou um aviso de recusa, conte ao usuário: os nomes vão sair menos certos. A saída tem quatro arquivos:
- `falas.txt`: falantes e trechos;
- `palavras.txt`: cada palavra com índice e horário, usado nos índices do roteiro;
- `duvidas.txt`: palavras com confiança abaixo de 0,6;
- `transcricao.json`.

**Segunda leitura:** faça para trechos duvidosos, falas com sotaque forte ou sobrepostas, e intervalos sem fala (para ver se escapou alguma). Em ficção, passe todos os diálogos, em janelas de 40 a 100 s.

```bash
python scripts/trechos.py <pasta> pt 103-115 143-184 418-520
```

`trechos.txt` acumula todas as rodadas (o `auditar.py` usa todas). **Terceira leitura:** onde as duas leituras ainda brigam, recorte janelas curtas, de 5 a 15 s. Janela curta muitas vezes resolve o que a longa embaralhou.

Compare as leituras. Não escolha a mais "bonita": escolha a que faz sentido no contexto do filme e marque a escolha como dúvida para o usuário. **Ficção:** o roteiro desempata. Se uma leitura dá "Só compra nas roubanças" e o roteiro tem uma fala sobre preço de aluguel, escolha o que soa parecido e faz sentido na cena, e marque `ESCUTAR` com as leituras e a fala do roteiro na nota. Uma leitura com som parecido com a fala do roteiro ("escutar aqui" ≈ "vai pedir o quê") é um bom indício.

**Revise os nomes contra o vocabulário:**

```bash
python scripts/revisar_nomes.py <pasta> vocabulario.json
```

O script lista em `nomes.txt` os nomes suspeitos em três níveis:
- **CERTEZA:** troca com nota no roteiro, depois de ler o contexto;
- **PROVÁVEL e DUVIDOSO:** **re-escuta dirigida** com `trechos.py <pasta> pt --vocab vocabulario.json <ini-fim>`, em janelas de 4 a 8 s, e `ESCUTAR` se continuar em dúvida.

Ele não troca palavra comum ("mais" não vira Matias) e não mexe na transcrição. Quando o usuário corrigir um nome na revisão, acrescente a forma errada em `soa_como` para os próximos vídeos.

**Pesquise os nomes que não estão no vocabulário:** comunidades, empresas, órgãos e siglas. A transcrição erra nomes com frequência, como "Poço Funo" no lugar de Poço Fundo ou uma sigla com uma letra trocada.

**Horários conflitantes:** se as leituras dão horários diferentes para a mesma frase, use `scripts/energia_perfil.py <pasta> <ini> <fim> 0.25`. A subida brusca de 10 a 15 dB é o início da voz.

## 3. Escrever o roteiro da legenda

Crie `config.json` a partir de `assets/exemplo_config.json` com:
- os trechos de Libras (`libras`: `[ini, fim, "esq"|"dir"|null]`, sendo `libras_padrao` o lado mais comum; em cinema, `"libras": []` e `"libras_padrao": null`);
- os `gcs`;
- os `sons` do CC;
- `fps` (o do arquivo, ex.: 23.976);
- os limites de caracteres por segundo por idioma;
- os códigos de idioma.

Depois escreva `roteiro_<lang>.txt` (formato descrito no topo de `scripts/montar.py`, exemplo em `assets/exemplo_roteiro_pt.txt`). Cada linha é uma legenda: `início-fim | linha 1 / linha 2 | nota de revisão`. Início e fim são índices de `palavras.txt` ou `t<segundos>`; use `t` quando o horário da palavra estiver errado.

Como escrever:
- **Uma ideia por legenda.** Quebre a linha por unidade de sentido: nunca entre artigo e substantivo, preposição e complemento, verbo auxiliar e principal, ou nome próprio composto. Se der, deixe as duas linhas com tamanhos parecidos.
- **Fala limpa:** tire hesitações, repetições e muletas que não carregam sentido, e condense frases rápidas. **Preserve o jeito de falar**: dialeto e concordância popular ficam como foram ditos, e não se "corrige" a fala de uma moradora. Concordância de quem fala a norma culta pode ser ajustada com discrição.
- **Ficção:** a fala é do personagem. Gíria, palavrão, concordância popular e bordão ("cê pira", "saca?", "velho") ficam. Corte só o que não cabe no tempo de leitura e anote.
- **Toda alteração de texto ganha nota** na terceira coluna. É a nota que vira a lista de revisão. Use as palavras-chave que `revisao.py` agrupa: `ESCUTAR` (o usuário precisa ouvir) e `CONFIRMAR` (som, falante ou horário incerto). Nota com `revisado` fica no roteiro como histórico, mas não aparece mais no `REVISAO.md`.
- **Falas sobrepostas** de duas pessoas vão numa legenda só, com travessão (`- fala A / - fala B`). Isso inclui frases em que uma pessoa começa e outra termina. Uma fala muito curta e solta é sinal de que provavelmente é diálogo.
- **Fala dita de uma vez fica numa legenda só**, mesmo que a transcrição separe as palavras com um buraco. Antes de dividir uma frase em duas legendas, confira na energia se há pausa de verdade.
- **Citações e imitações** ficam entre aspas.
- **Trecho que nem o usuário entende sai** em todas as versões. Não invente nem deixe `[inaudível]` na legenda simples.
- **CC/LSE:** use `[Nome]` no começo da legenda quando a pessoa fala fora de quadro ou quando muda quem fala. Os sons entram com `cc t<ini>-t<fim> | [música]` ou com uma chave de `sons`. Só marque música ou som que você tem certeza de que existe; pergunte ao usuário sobre os trechos incertos (`CONFIRMAR`), porque você não ouve o áudio.
- **Música com letra:** não transcreva letra protegida por direito autoral. Na LSE, identifique a música (`[♪ "Título", na voz de Fulana]`) e peça ao usuário a letra que veio com a licença, se quiserem legendá-la.
- **Cartelas e título:** nas traduções, legende o título do filme sobre a cartela e qualquer letreiro que a história precise. Peça o título internacional oficial. Créditos não se legendam.
- **Números:** até dez por extenso; acima, em algarismos ("193.", "três horas e meia").
- **Fala interrompida:** o motor grava como travessão colado ("uma coisa de—"). Na legenda, use reticências ("uma coisa de...").
- **Nome corrigido** pelo vocabulário ganha nota (`nome: Alina -> Lina`), para o usuário ver o que mudou.

## 4. Montar, auditar e corrigir até não sobrar aviso

```bash
python scripts/montar.py <pasta> pt
```

O script calcula os tempos. A legenda:
- entra 1 quadro antes da voz, conferido pela energia, só quando há silêncio antes (em fala corrida, o detector confunde a palavra anterior);
- cola no corte quando começa ou termina perto dele;
- fica no máximo 7 s na tela;
- emenda na próxima quando o buraco entre as duas é menor que 0,5 s;
- respeita o intervalo mínimo de 2 quadros entre legendas.

Na versão CC, a identificação de falante entra na primeira linha mantendo a quebra do roteiro; só se não couber o texto é requebrado. O script gera `saida/*.srt`, `*.srv3` e `*_CC.srt`.

Trate cada aviso:
- **CPS alto:** condense o texto, redistribua palavras entre blocos vizinhos, ou junte uma fala curta com a resposta numa legenda de diálogo. Até cerca de 20 car./s é aceitável quando condensar muda o sentido; liste esses casos para o usuário.
- **CURTA:** junte com a fala vizinha em diálogo com travessão.
- **SAI ANTES DA FALA TERMINAR:** divida o bloco. Normalmente ele passaria de 7 s.
- **LINHA > 42** ou **CC não cabe:** reescreva.
- **PISCA PERTO DO CORTE:** ajuste os índices. Se a fala continua depois do corte, a legenda pode atravessá-lo; anote como exceção justificada.

**Audite a sincronia. É obrigatório, mesmo sem nenhum aviso:**

```bash
python scripts/auditar.py <pasta>            # mostra os suspeitos
python scripts/auditar.py <pasta> --aplicar  # troca os inícios em todos os roteiro_*.txt
```

A transcrição às vezes marca a primeira palavra da frase segundos antes da voz (num curta de 18 min, 12 legendas entravam de 0,3 s a 2,7 s antes da fala, e `montar.py` não avisou nenhuma). O script cruza a onda de áudio, a segunda leitura e o espaço entre as palavras, e também aponta **FIM SUSPEITO**: palavra curta que "dura" segundos, deixando a legenda tempo demais na tela. Confira os casos de **CONFERIR À MÃO** com `energia_perfil.py`. Rode `montar.py` de novo depois.

**Confira visualmente:**

```bash
python scripts/prints.py "<video>" saida/x.srv3 frames/prev 88 400 205
```

YouTube: escolha momentos com Libras à direita, Libras à esquerda, GC na tela e sem Libras, e gere também uma imagem com `--centro` para mostrar o que a posição padrão cobriria. Cinema: confira diálogo com travessão, cena clara (legibilidade), a cartela do título nas traduções, e quadros meio segundo antes e logo depois do início de falas auditadas (antes da voz não pode haver legenda).

## 5. Traduzir

Traduza a partir da versão **final e revisada** do roteiro em português, com os mesmos índices na primeira coluna. Assim as faixas ficam sincronizadas, e `auditar.py --aplicar` corrige todas de uma vez.

- Monte primeiro um glossário: termos técnicos, nomes que ficam no original e nomes que se traduzem.
- **Mantenha** o termo original quando o próprio sentido da frase depende dele (ex.: "aprendam a falar Vale do Rio Claro", quando a frase defende o nome original).
- Use vocabulário da variante pedida (ex.: "frijolitos" e "maicito" no espanhol latino-americano; "rentar" e "departamento", não "alquilar" e "piso") e o formato numérico de cada língua.
- **Ficção:** traduza o registro, não as palavras. Gíria vira gíria equivalente ("velho" → "man"; "amigo"/"hermano"), palavrão vira palavrão, e referência local sem equivalente vira o sentido ("X-tudo" → "burger"). Erro de concordância proposital não se reproduz; anote.
- Limites de velocidade: inglês até 20 car./s, espanhol até 17.
- Rode `montar.py` para cada idioma e trate os avisos.

## 6. Entregar e pedir revisão

Monte a pasta `legendas/` no projeto:

| Pasta | O quê |
|---|---|
| `arquivo_23976/` (ou a cadência do arquivo) | SRT de cada idioma e o LSE (`_CC` renomeado para `_LSE` em cinema). Para festival, plataforma e exibição em arquivo |
| `dcp_24fps/` | **Cinema:** saída de `dcp.py` |
| `youtube/` | SRV3 de cada idioma |
| `trabalho/` | roteiros, `config.json`, transcrição, `trechos*.txt`, `cortes.txt`, `energia.bin` e uma cópia de `scripts/`, para refazer tudo depois das correções |
| `REVISAO.md` | `python scripts/revisao.py <pasta> "<Título>" legendas/REVISAO.md` |

**Cinema, DCP:**

```bash
python scripts/dcp.py <pasta>/saida "<TITULO>" 23.976 saida/X_pt-BR.srt saida/X_pt-BR_CC.srt saida/X_en-US.srt ...
```

Para cada SRT, gera `_DCP24.srt`, `_SMPTE.xml` (ST 428-7) e `_Interop.xml` (CineCanvas). A conversão é por quadro: o quadro n do vídeo continua sendo o quadro n no DCP, então a legenda acompanha a aceleração de 23,976 para 24. Diga ao usuário para importar no DCP-o-matic o `_DCP24.srt` ou o `_SMPTE.xml` e conferir no preview a primeira e a última fala. Detalhes em `references/regras.md`.

**YouTube:** no Studio, a legenda estilizada (SRV3) vai no idioma principal. O Studio aceita só uma faixa por idioma; se o usuário quiser CC além da legenda no mesmo idioma, sugira subir o CC numa variante, por exemplo "Português" sem país ou "Português (Portugal)", e explique a troca. Os SRT ficam de reserva.

**Revisão:**
- Diga ao usuário o que precisa ser ouvido (`ESCUTAR`) e confirmado (`CONFIRMAR`), com os tempos.
- O `REVISAO.md` mostra **só o que está pendente**. Item que o usuário já viu leva `revisado` na nota e sai do documento; quando ele disser que olhou tudo, marque todas as notas e o documento passa a dizer que não há pendência.
- Quando o usuário mandar correções, aplique em **todos os idiomas**, marque `revisado` na nota, rode `montar.py`, `auditar.py`, `dcp.py` e `revisao.py` de novo e recopie os arquivos.
- Quando o usuário disser que **uma legenda está adiantada, audite o filme inteiro**, não só aquela: o mesmo erro costuma se repetir. E quando um erro de texto empurra as falas (uma fala que não existe ocupa o lugar da seguinte), o sintoma relatado é "a partir daqui está adiantado".

## 7. Documento ilustrado (PDF) e mensagem

Quando pedirem, siga `references/relatorio.md`. Em resumo:
- a primeira página traz tudo de forma sucinta, inclusive o pedido de revisão com prazo;
- as páginas seguintes detalham, com prints e gráficos;
- o anexo traz os ajustes;
- o texto explica as **escolhas** e não o processo: sem citar ferramentas, IA ou "primeira e segunda leitura";
- a mensagem de WhatsApp tem 3 ou 4 linhas.

`assets/exemplo_relatorio.py` é um gerador completo para um documentário no YouTube; `assets/exemplo_relatorio_ficcao.py`, para um curta de ficção no cinema. Os dois usam um projeto fictício. Parta do que tiver o mesmo destino e gênero, adapte os textos e use as funções de gráfico. Se o usuário já revisou tudo, o PDF não traz pedido de revisão nem anexo de ajustes. Para conferir o PDF, use `scripts/pdf_paginas.py`, depois de `pip install pypdfium2`.

## Armadilhas já vistas

- Repetição de palavra no meio da frase, como "nós não quer ela, nós não quer ela", desperdiça tempo de leitura. Corte a repetição e anote.
- Fala de outra pessoa dentro de uma citação (alguém completa a frase): use travessão, não junte tudo numa fala só.
- Diarização (rótulo de falante) erra em grupo, em rádio e em diálogo rápido entre dois personagens; às vezes junta uma cena inteira num falante só. Confirme quem fala pelos frames, pelo sentido e pelo roteiro.
- A primeira transcrição pode trazer uma frase inteira inventada em ruído (uma frase em inglês num trecho de barulho de moto). Ela costuma ter confiança baixa e não fazer sentido; compare com a segunda leitura.
- **Palavra fantasma:** um "né?" no fim de uma fala virou "E eu?", que virou uma legenda "E essa?" de outro personagem. Isso adiantou todas as falas seguintes em uma. Fala curta que só uma leitura ouviu, sem pausa antes e sem resposta, provavelmente é fim da fala anterior.
- **Horário da primeira palavra adiantado** e **fim de palavra esticado:** `auditar.py` pega os dois. Não pule.
- **Fala rápida dividida:** "Ah, para, cara! Outra vez, não!" foi dito de uma vez, mas uma leitura pegou só o começo, dois segundos antes. Não divida uma frase sem pausa confirmada na energia.
- **Ficção:** o roteiro não é a fala. Nomes mudam no set (no roteiro "Paulo", no filme "Renato") e falas inteiras são improvisadas. Use o roteiro para desempatar, nunca para preencher.
- **Artigo colado no nome:** "a Lina" vira "Alina". `revisar_nomes.py` pega esse caso como certeza.
- **Vocabulário achata o que foi dito de propósito:** se alguém discute a pronúncia do próprio nome ("é Lina ou Lena?"), o motor com vocabulário e a revisão escrevem tudo igual. Ponha o índice em `manter`.
- **Lista antiga de "errado → certo" pode estar errada:** confira contra os créditos antes de usar. Uma regra feita de memória já trocou um sobrenome certo pelo errado em todos os textos.
- No Windows, use `PYTHONIOENCODING=utf-8` para imprimir acentos. Escrever roteiros por heredoc no shell quebra quando o texto tem aspas; grave o arquivo diretamente (editor ou escrita de arquivo do agente).
