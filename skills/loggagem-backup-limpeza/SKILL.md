---
name: loggagem-backup-limpeza
description: >-
  Guia passo a passo, didático e interativo para loggagem audiovisual, backup seguro com
  verificação criptográfica (SHA-256) e limpeza/desduplicação sem risco de perda de dados
  em qualquer computador (Windows, macOS ou Linux) e com um ou mais HDs internos, externos,
  cartões ou NAS. Use quando o usuário pedir para fazer backup de pastas grandes/vídeos,
  organizar HDs de loggagem, encontrar arquivos duplicados ou liberar espaço com segurança.
---

# Loggagem, Backup Seguro e Limpeza Interativa

Este fluxo conduz qualquer operação de backup, loggagem de mídia e limpeza de discos com **risco zero de perda de dados**, explicando cada etapa de forma didática e pedindo **aprovação explícita do usuário antes de qualquer ação que altere arquivos**.

## Regras de Ouro (Invioláveis)

1. **Nunca apagar arquivos do usuário automaticamente:** toda limpeza deve apenas **mover** arquivos dentro do mesmo volume para uma pasta única de revisão por disco (ex.: `C:\_PARA_APAGAR_REVISAO\`, `D:\_PARA_APAGAR_REVISAO\`). **Quem deleta é sempre o usuário**, após revisar.
2. **Aprovação a cada fase:** antes de copiar e antes de mover, apresente o diagnóstico, explique o que entendeu, sugira a melhor opção para o contexto e aguarde o "ok" do usuário.
3. **Respeito absoluto a pastas intocáveis:** pergunte explicitamente quais pastas não devem ser tocadas e exclua-as de todas as etapas.
4. **Cópia só é considerada concluída após verificação bit a bit:** todo backup deve ser validado por hash (SHA-256) comparando origem vs. destino, gerando manifesto salvo no próprio destino.
5. **Reversibilidade total:** toda movimentação para revisão gera um `_mapa_restauracao.csv` dentro da pasta de revisão (`CaminhoOriginal -> CaminhoRevisao`).

---

## Fluxo Passo a Passo

### Fase 1 — Levantamento de Discos e Contexto (Perguntas Iniciais)

1. Liste os volumes/discos conectados (espaço livre, capacidade total, sistema de arquivos, rótulo) usando comandos somente leitura.
   - *Windows:* `[System.IO.DriveInfo]::GetDrives()`
   - *macOS/Linux:* `df -h` / `lsblk`
2. Pergunte ao usuário de forma objetiva:
   - Quais são as **origens** (pastas específicas, perfil inteiro, cartões SD, ou varredura automática por arquivos grandes)?
   - Quais são os **destinos** (um ou mais HDs externos/NAS) e se prefere criar uma pasta datada (`BACKUP_PC_AAAA-MM-DD`) ou integrar a uma estrutura existente?
   - Existem **pastas intocáveis** que não devem ser copiadas nem movidas?
   - Há outros perfis de usuário no computador ou ferramentas visuais já instaladas (ex.: **WizTree** no Windows, **DaisyDisk/ncdu** no macOS/Linux) que podem complementar a revisão?

### Fase 2 — Varredura Somente Leitura da(s) Origem(ns)

Execute um script somente leitura nas origens aprovadas para mapear:
- **Maiores pastas e vídeos** (`.mp4`, `.mov`, `.mkv`, `.mts`, `.mxf`, `.braw`, `.r3d`, etc.) e projetos de áudio/foto.
- **Instaladores, compactados e downloads incompletos** (`.exe`, `.msi`, `.dmg`, `.pkg`, `.iso`, `.zip`, `.rar`, `.7z`, `.crdownload`, `.part`).
  - *Boa prática:* antes de sugerir remoção de arquivos `.zip`/`.rar`, inspecione o conteúdo interno e confira se os arquivos já estão extraídos em outra pasta (atenção a arquivos apenas renomeados com prefixos como `1-`, `2-`).
- **Duplicatas internas na origem** (≥ 10 MB): agrupe primeiro por tamanho exato → hash parcial rápido (primeiros 64 KB + meio 64 KB + últimos 64 KB) → confirmação **SHA-256 completa**.

### Fase 3 — Auditoria do(s) Destino(s) (Anti-Duplicação Cruzada e Interna)

Antes de copiar qualquer arquivo para o(s) HD(s) de destino, ofereça e execute duas checagens:
1. **Sobreposição Origem × Destino(s):** confira se algum arquivo planejado para backup **já existe** em qualquer HD de destino (tamanho exato → hash parcial → **confirmação SHA-256 100%**). Arquivos já existentes devem ser **pulados automaticamente** e registrados em `pulados_duplicados.txt` com o caminho da cópia master no destino.
2. **Duplicatas internas no(s) próprio(s) HD(s) de destino:** identifique pastas antigas duplicadas, quarentenas antigas, caches de edição (Premiere/DaVinci/Final Cut) e cartões de câmera/drone descarregados em duplicidade.
   - **Cuidado crítico com falsos positivos:**
     - **Nunca** marque uma pasta inteira como duplicada sem comparar **100% dos arquivos internos** contra a pasta ativa — pastas antigas frequentemente misturam 98% de duplicatas com 2% de arquivos únicos valiosos.
     - **Atenção a arquivos com nomes/numerações diferentes e conteúdo igual:** em acervos de rádio/TV/playlists (ex.: vMix, OBS, reprises numeradas `PROG-105` e `PROG-106`), duplicatas podem ser intencionais. **Mostre exemplos reais ao usuário e recomende não mexer** nesses casos.

### Fase 4 — Plano Estruturado e Aprovação

Crie um plano claro (em Markdown / artifact se for extenso) contendo:
- Diagnóstico de espaço (antes e projeção depois).
- Estrutura proposta no(s) destino(s) agrupada por categoria/projeto.
- Lista explícita de **pastas intocáveis** e de **duplicatas puladas**.
- Lista separada do que é candidato à revisão/limpeza (com exemplos reais em caso de dúvida).
- **Aguarde aprovação explícita** e eventuais comentários do usuário antes de iniciar a Fase 5.

### Fase 5 — Cópia Resiliente + Verificação Criptográfica (SHA-256)

Salve um script reutilizável no workspace do usuário e execute em duas etapas:
1. **Cópia tolerante a falhas (sem apagar origem):**
   - *Windows:* `robocopy <origem> <destino> /E /Z /R:3 /W:5 /COPY:DAT /NP /NFL /NDL /UNILOG+:<log>` (exit code `< 8` = sucesso).
   - *macOS/Linux:* `rsync -a --partial --itemize-changes --log-file=<log> <origem> <destino>`.
2. **Verificação 100% bit a bit (Origem == Destino):**
   - Calcule o **SHA-256** de cada arquivo na origem e no destino.
   - Salve no destino (ex.: `_MANIFESTOS_SHA256/`):
     - `manifesto_sha256.csv` (`Status`, `SizeBytes`, `SourceSHA256`, `DestSHA256`, `SourcePath`, `DestPath`)
     - `robocopy.log` / `rsync.log`
     - `pulados_duplicados.txt`
   - **Regra de parada:** se houver **qualquer** falha de cópia ou divergência de hash, interrompa imediatamente, reporte o erro e **não avance para a Fase 6**.

### Fase 6 — Movimentação para Pasta Única de Revisão por Disco (Sem Apagar!)

Somente após o backup validado 100% e **nova aprovação explícita do usuário** detalhando o que será movido:
1. Crie **uma pasta de revisão na raiz de cada volume envolvido** (ex.: `C:\_PARA_APAGAR_REVISAO\`, `D:\_PARA_APAGAR_REVISAO\`), organizada em subpastas claras por motivo (ex.: `01_Lixo_e_Duplicados`, `02_Ja_Backupeado_SHA256`, `03_Cache_Edicao`, etc.).
2. Mova os arquivos dentro do **mesmo volume** (operação instantânea de metadados, sem cópia e sem exclusão).
   - Em grupos de cópias excedentes no mesmo HD, **mantenha sempre 1 cópia original no lugar** (preferindo o caminho mais limpo/curto) e mova apenas as cópias extras.
   - Pergunte antes se o usuário autoriza remover **apenas diretórios 100% vazios** deixados para trás (verificando sempre que têm 0 entradas antes de remover; jamais deletar arquivos).
3. Gere `_mapa_restauracao.csv` dentro de cada pasta de revisão.
4. Entregue o resumo final informando exatamente o espaço que será liberado em cada disco quando o usuário revisar (ex.: via Explorador ou WizTree) e deletar as pastas manualmente.

---

## Armadilhas Técnicas a Evitar (Checklist Obrigatório)

- **Windows PowerShell 5.1 e acentos:** sempre salve scripts `.ps1` em **UTF-8 com BOM** para evitar corrupção de caminhos com acentos (`ç`, `ã`, `é`, `ª`, `º`).
- **Limite `MAX_PATH` (260 caracteres) no Windows:** ao mover ou ler árvores profundas de projetos (Premiere, DaVinci, backups aninhados), use o prefixo estendido `\\?\` com APIs .NET (`[System.IO.File]::Move`, `[System.IO.Directory]::CreateDirectory`).
- **Arquivos bloqueados ou com permissão restrita:** abra arquivos para hash com `FileShare.ReadWrite` e envolva leitura/movimentação em `try/catch` — em caso de bloqueio, pule o arquivo (deixando-o intacto) e registre aviso, sem abortar o lote inteiro.
- **Performance em HDs externos grandes (vários TB):** nunca calcule SHA-256 completo de terabytes inteiros na descoberta inicial. Use sempre o filtro em 3 estágios: **tamanho exato (instantâneo) → hash parcial 192 KB (milissegundos) → SHA-256 completo apenas nos candidatos empatados**.
- **Sobrescrita acidental:** nunca sobrescreva nem delete um arquivo se o destino já existir na pasta de revisão; gere um sufixo único (`_dup_<id>`) para garantir zero perda.
