# PDF ilustrado de apresentação e revisão

Documento para a equipe ou cliente: mostra o que foi entregue, explica as escolhas e pede revisão com prazo. Explique **escolhas e critérios** (por exemplo, "a legenda entra com a voz, conferida na forma de onda"). Não descreva o processo nem as ferramentas: nada de IA, nomes de serviços, scripts ou "primeira e segunda leitura". Notas internas do roteiro precisam ser reescritas em linguagem final antes de entrar no anexo (veja `TROCAS` e `nota_final` em `assets/exemplo_relatorio.py`).

## Estrutura

1. **Página 1, resumo completo:**
   - capa com o título do vídeo, o canal, a data de estreia e a duração;
   - 4 números em destaque: quantidade de legendas, faixas entregues, linha mais longa e % dentro do ritmo de leitura;
   - tabela de arquivos e de onde sobe cada um;
   - as escolhas principais, uma linha cada;
   - **caixa de pedido de revisão**, com prazo (dia e período), o que conferir, como enviar ("tempo mm:ss · texto atual → correção") e o que acontece sem retorno.
2. **O filme e quem fala:** contexto do tema, linha do tempo de falas por pessoa (gráfico em raias), tabela de entrevistados com os tempos em que aparecem, e glossário de nomes e siglas.
3. **Ritmo de leitura:** tabela de regras e resultados, histogramas de caracteres por segundo por idioma com a linha do limite, histograma de duração, e exemplos de quebra de linha (evitado × adotado).
4. **Sincronia:** os critérios; gráfico da energia da voz com os blocos de legenda e os cortes em um trecho real; prints de diálogo com travessão.
5. **Posição na tela:** par antes/depois (posição padrão × ajustada), raias da posição ao longo do filme, 3 prints (Libras de cada lado, GC no topo, sem Libras) e o visual escolhido.
6. **Formatos e envio:** tabela SRV3 × SRT com as limitações, passo a passo no Studio, preferência do espectador.
7. **CC:** o que traz (falantes, sons, origem da voz) e prints.
8. **Texto:** exemplos de fala × legenda e correções de nomes, com tempo.
9. **Traduções:** glossário em três colunas com a justificativa de cada escolha, e prints de cada idioma.
10. **Anexo:** todos os ajustes de texto (tempo, legenda, ajuste).

Comece cada seção numa página nova se ela não couber inteira, para não deixar imagens órfãs.

## Variante: ficção para cinema

`assets/exemplo_relatorio_ficcao.py` é o gerador do "Até Logo" (curta de ficção, DCP). Muda em relação ao de documentário:

- **Página 1:** a tabela de entrega é por pasta (`arquivo_23976/`, `dcp_24fps/`, `youtube/`). Se ainda há pendência, entra a caixa de pedido de revisão. **Se o usuário já revisou tudo, não há pedido nem anexo:** uma caixa verde "Revisão concluída" diz só isso, mais qualquer mudança feita depois da revisão. Item já revisado não aparece no documento.
- **O filme e quem fala:** sinopse curta (o que a legenda precisa saber da história), raias por personagem lidas da versão para surdos (`[Nome]` marca a troca, travessão é diálogo, colchete sozinho é som), e tabela de personagens com "como reconhecer em cena" (figurino, trocas) e a primeira fala.
- **Sem a página de posição/Libras** (cinema: embaixo, no centro). No lugar, **Cinema: DCP e festivais**: por que a conversão é quadro a quadro (com o número do quadro real da primeira fala), tabela de formatos, passo a passo no DCP-o-matic com a primeira e a última fala para conferir.
- **LSE** no lugar de CC, com a música identificada e a nota de que a letra não está legendada.
- **Texto:** fala do personagem preservada (gíria, palavrão, concordância popular), exemplos de condensação e as diferenças entre roteiro e filme.
- **Traduções:** glossário de registro e gíria; prints do título legendado sobre a cartela.
- **Não atribua a revisão a ninguém** ("revisado pelo diretor") sem saber quem revisou. Escreva "revisadas".
- **Confira os quadros dos sons:** ao gerar o print de uma indicação de som, veja se a imagem mostra o que ela descreve. No "Até Logo", o print revelou que `[o fogo crepita na bag]` entrava 6 s antes de o fogo aparecer.

## Como gerar

- Escreva o HTML com CSS de impressão (`@page { size: A4; margin: 14mm }`, `.page { page-break-after: always }`) e imprima com Edge ou Chrome headless:
  `msedge --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf="saida.pdf" "file:///.../relatorio.html"`
- Não use rodapé com `position: fixed`: no Chrome ele aparece no topo das páginas, sobre o título.
- Use gráficos SVG estáticos (funções `raias`, `hist`, `hist_dur` e `onda` do exemplo). Siga a skill **dataviz** para cores e marcas: paleta categórica em ordem fixa, eixos discretos, legenda e rótulos diretos.
- Os prints vêm de `scripts/prints.py` (1280 px).
- **Confira o resultado:** `scripts/pdf_paginas.py` e leia as imagens. Procure título sobreposto, imagem órfã, tabela cortada, número que não bate com os arquivos e menção ao processo.
- Todos os números do documento (contagens, %, durações, tempos mm:ss) devem vir dos arquivos finais. Recalcule depois de qualquer correção.

## Mensagem de WhatsApp

De 3 a 4 linhas: o que é o documento, o que se pede e o prazo. Sem jargão. Exemplo:

> Oi, pessoal! Segue o PDF com as legendas de "<título>" (pt-BR, CC, inglês e espanhol) para a estreia de <data>. A primeira página resume tudo; as demais explicam as escolhas, com imagens. Peço que revisem e mandem correções até <prazo>, indicando o tempo no vídeo e o texto a corrigir. 🙏
