# Vocabulário do filme: nomes certos e regras de estilo

A transcrição erra nome próprio sempre, e o erro passa para a legenda. Num acervo real de making of (106 mil palavras, 437 vídeos), **quase 1 em cada 4 menções de nome saiu errada**, mesmo com o nome escrito certo no roteiro e nos créditos.

- Uma personagem apareceu certa 1 vez e errada 85 vezes, em cinco grafias.
- "a Lina" virou "Alina": o artigo grudou no nome.
- Um entrevistado foi transcrito com o nome de outra pessoa da equipe que tinha som parecido.

Este documento diz como montar o vocabulário, como usá-lo antes e depois da transcrição e o que **não** fazer.

## 1. Montar o vocabulário (`vocabulario.json`)

Formato em `assets/exemplo_vocabulario.json`. Ordem de autoridade da grafia:

1. **Créditos e ficha técnica:** a fonte mais confiável para o nome de quem aparece. Peça sempre, inclusive o rolo de créditos (dá para ler pelos frames).
2. **Roteiro** (ficção): personagens, lugares, famílias. Nomes mudam no set, então confira no áudio.
3. **GCs e cartelas** do próprio vídeo, e a descrição do vídeo publicado.
4. **O que o usuário informar.**

Cuidados:
- **Quando duas fontes divergem, pergunte.**
  - Um dicionário "errado → certo" feito antes, de memória, pode estar errado e espalhar o erro em tudo.
  - Isso já aconteceu: uma regra trocava o sobrenome certo de um técnico pelo errado.
- **Sobrenome igual com grafias diferentes** (mãe "Souza", filho "Sousa"): a comparação palavra por palavra não distingue. Ponha a regra de duas palavras em `soa_como` ("Ana Sousa" → "Ana Souza").
- **Pessoa sem nome conhecido** ("o responsável pelo seguro") não entra no vocabulário.
- **Coisa que aparece na imagem e não é do filme** (pôster, disco, quadro de bastidor) também não entra como pessoa.

Campos:
- `soa_como`: formas erradas já vistas. Entram só as que **nunca** são palavra comum naquele filme. "Caiu" não pode ser `soa_como` de Caio.
- `nunca_trocar`: palavras e nomes que parecem nome do vocabulário e não devem ser trocados (nomes de terceiros, "Brasil" × Brasília, "Atmos" de Dolby Atmos).
- `manter`: índices de `palavras.txt` que o usuário mandou deixar como foram ditos. Exemplo: a atriz discute a pronúncia, "é Lina ou Lena?", e ali "Lena" está certo.

## 2. Antes da transcrição: mandar o vocabulário ao motor

| Motor | Como | Observação |
|---|---|---|
| AssemblyAI (modelo atual) | `keyterms_prompt` (lista de termos) | Não combinar com `prompt`. Escreva cada termo com a grafia e a caixa que devem sair. **Testado** em 3 trechos reais (dez/2026): todos os nomes que saíam errados sem a lista saíram certos com ela, inclusive artigo colado e sobrenome. Mas um nome parecido com outro saiu na grafia mais comum ("Liane" em vez de "Lianne"): para isso servem `soa_como` e `revisar_nomes.py`. |
| AssemblyAI | `custom_spelling` (`from` → `to`) | É troca de texto feita pelo serviço depois de transcrever: sem contexto, troca **sempre**. Só para formas que nunca são palavra comum. |
| AssemblyAI (modelo antigo) | `word_boost` + `boost_param` | `comum.py` tenta nesta ordem e **avisa** qual foi aceito. |
| Deepgram Nova-3 | `keyterm` | Termos simples, sem peso, com limite de quantidade. |
| Speechmatics | `additional_vocab` com `sounds_like` | Aceita a lista "soa como" direto. |
| Whisper (local) | `initial_prompt` (ou `hotwords`) | Num teste com 3 trechos, corrigiu 4 de 4 nomes e gastou de 8 % a 53 % mais tempo. O `hotwords` mudou uma palavra vizinha ("a" → "na"). |
| NVIDIA NeMo / Parakeet | *Word boosting* (GPU-PB) | Funciona em modelos TDT sem retreinar. No sherpa-onnx, os hotwords precisam de `bpe.vocab`, senão são ignorados **em silêncio**. |

O vocabulário "achata" casos legítimos: na discussão de pronúncia, tudo vira a forma do vocabulário. No teste com a AssemblyAI, a atriz que perguntava "é Lena ou Lina?" saiu como "Lina ou Lina?". Por isso a revisão depois continua obrigatória.

## 3. Depois da transcrição: `revisar_nomes.py`

```bash
python scripts/revisar_nomes.py <pasta> vocabulario.json
```

O script lê `transcricao.json`, não altera nada e escreve `nomes.txt` e `nomes.json` com três níveis. As regras foram medidas no acervo citado acima, com rótulo humano par a par:

| Jeito de achar | Corrige certo | Troca errado |
|---|---|---|
| Qualquer palavra parecida com um nome (nota ≥ 0,80) | 280 | **2.610** ("mais" → Matias, "cara" → Carla, "vamos" → Ramos) |
| Só palavra com maiúscula | 280 | 429 (começo de frase: "Vamos", "Calma") |
| Maiúscula + nunca aparece em minúscula no resto da transcrição | 280 | 53 |
| **+ mesmo som ou artigo colado → nível CERTEZA** | **167** | **0** |
| + grafia parecida ≥ 0,85 → nível PROVÁVEL | +49 | 14 |

Como usar os níveis:
- **CERTEZA:** pode ir para o roteiro da legenda com nota (`nome: Alina -> Lina`). Antes, leia o contexto de cada caso, porque pode ser alguém discutindo o próprio nome (vira `manter`).
- **PROVÁVEL e DUVIDOSO:** faça a **re-escuta dirigida**, `trechos.py <pasta> <idioma> --vocab vocabulario.json <ini-fim> ...`, com janelas de 4 a 8 s em volta do suspeito.
  - Se a leitura com vocabulário ouvir o nome, troque e anote.
  - Se não ouvir, marque `ESCUTAR` com as duas formas.
- **Duas palavras desempatam:** "Vó Nunes" é a atriz Lia Nunnes, mas "Zé Nunes" é outra pessoa citada. Use `soa_como` de duas palavras e `nunca_trocar`.

## 4. Regras de estilo e pontuação

Não são nomes, mas seguem a mesma lógica: uma lista de regras, com exemplos e níveis.

- **Pontuação** (aplica sempre):
  - fala interrompida que o motor grava com travessão colado ("uma coisa de—") vira reticências na legenda ("uma coisa de...");
  - nada de espaço antes de sinal.
- **Estilo da casa** (o usuário escolhe no passo 0):
  - números até dez por extenso;
  - aspas em citação;
  - "tá" × "está" (o padrão é manter como foi dito).
- **Erros comuns do motor** (sugestão, nunca automático): palavra repetida por falha do motor, "né" duplicado, frase inventada em ruído.

**A transcrição original não muda:** as regras valem para o texto da legenda, e toda alteração ganha nota no roteiro.

## 5. Programas que fazem algo parecido (para comparar)

| Programa | O que tem |
|---|---|
| Descript | Glossário de transcrição (até 1.000 termos); depois de 3 correções iguais, o termo entra sozinho. Só inglês. |
| Happy Scribe | Glossário anexado antes de transcrever, reaproveitado no projeto. |
| Trint | Dicionário de nomes e jargão. |
| Speechmatics, AssemblyAI, Deepgram | Vocabulário por API (Seção 2). |

Nenhum deles cruza roteiro + créditos + GCs, nem revisa uma transcrição pronta com níveis medidos e re-escuta dirigida. É isso que esta skill faz.
