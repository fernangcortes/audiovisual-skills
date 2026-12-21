# Audiovisual Skills

Coleção de **Agent Skills** (compatíveis com Google Antigravity e outros agentes baseados em `SKILL.md`) voltadas para fluxos de trabalho audiovisuais: loggagem, backup verificado, organização de acervos, edição e pós-produção.

## Catálogo de Skills

| Skill | Descrição | Pasta |
| :--- | :--- | :--- |
| **`loggagem-backup-limpeza`** | Guia passo a passo, didático e interativo para loggagem audiovisual, backup seguro com verificação SHA-256 e limpeza/desduplicação sem risco de perda de dados (Windows, macOS e Linux). | [`skills/loggagem-backup-limpeza/SKILL.md`](./skills/loggagem-backup-limpeza/SKILL.md) |
| **`legendas-youtube`** | Legendas profissionais a partir do vídeo, para YouTube e cinema (festival, DCP), de documentário ou ficção: transcrição revisada com vocabulário do filme (nomes conferidos contra créditos e roteiro), sincronia auditada na onda de áudio, regras de legibilidade, versão para surdos (CC/LSE), traduções, SRT/SRV3, XML SMPTE e Interop para DCP a 24 fps, lista de revisão e relatório em PDF. Requer Python 3, ffmpeg e uma chave da AssemblyAI (`ASSEMBLYAI_API_KEY`). | [`skills/legendas-youtube/SKILL.md`](./skills/legendas-youtube/SKILL.md) |

---

## Como usar

### No Google Antigravity (Global — disponível em todos os projetos)
Copie a pasta da skill desejada para o diretório global de skills:
- **Windows:** `%USERPROFILE%\.gemini\config\skills\<nome-da-skill>\`
- **macOS / Linux:** `~/.gemini/config/skills/<nome-da-skill>/`

### Em um projeto específico (Workspace)
Copie a pasta da skill para:
- `<raiz-do-projeto>/.agents/skills/<nome-da-skill>/`

---

## Como adicionar novas skills no futuro

Crie uma nova pasta em `skills/<nome-da-skill>/` contendo:

```text
skills/<nome-da-skill>/
├── SKILL.md          # Obrigatório: frontmatter YAML (name, description) + instruções
├── scripts/          # Opcional: scripts auxiliares
└── references/       # Opcional: documentação complementar
```

Em seguida, adicione a nova skill na tabela do catálogo acima.
