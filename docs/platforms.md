[Назад к README](../README.md)

# Поддерживаемые платформы и пути установки

Пути и цели сверены 2026-12-30 с официальной документацией платформ и таблицей целей [`skills@1.13.1`](https://unpkg.com/skills@1.13.1/docs/agents.md). Наличие пути означает, что платформа документирует загрузку Agent Skills из этого каталога; живое поведение HonestProse 2.6.0 на большинстве платформ не проверялось (см. [матрицу совместимости](compatibility.md)).

## Популярные маршруты

| Платформа или агент | Как установить | Глобальный путь |
| --- | --- | --- |
| ChatGPT web и ChatGPT desktop | Загрузить ZIP из шести файлов: **Plugins → Skills → Add → Upload from your computer**; см. [ChatGPT web](installation.md#chatgpt-web) | Нет, загрузка через интерфейс |
| Claude Code | Плагин из маркетплейса или клон; см. [Claude Code](installation.md#claude-code) | `~/.claude/skills/honestprose` |
| claude.ai | Загрузить ZIP из шести файлов: **Plugins → Add → Upload plugin** или `claude.ai/plugins`; см. [claude.ai](installation.md#claudeai) | Нет, загрузка через интерфейс |
| Claude Desktop | Плагин из маркетплейса или организации; standalone-загрузка ZIP не подтверждена | Нет, плагин через интерфейс |
| Cursor | Клон в общий каталог; см. [Cursor](installation.md#cursor) | `~/.agents/skills/honestprose` (общий для Cursor и Grok Build) или `~/.cursor/skills/honestprose` |
| Codex CLI и IDE | Клон в `~/.agents/skills/honestprose` или Skills CLI целью `codex`; см. [Codex](installation.md#codex-cli-и-ide) | `~/.agents/skills/honestprose` |
| GitHub Copilot | Клон в `~/.copilot/skills/honestprose` или `~/.agents/skills/honestprose`; см. [GitHub Copilot](installation.md#github-copilot) | `~/.copilot/skills/honestprose` или `~/.agents/skills/honestprose` |
| Gemini CLI | Клон в `~/.gemini/skills/honestprose` или `~/.agents/skills/honestprose`; см. [Gemini CLI](installation.md#gemini-cli) | `~/.gemini/skills/honestprose` или `~/.agents/skills/honestprose` |
| OpenCode | Клон в `~/.config/opencode/skills/honestprose` или `~/.agents/skills/honestprose`; см. [OpenCode](installation.md#opencode) | `~/.config/opencode/skills/honestprose` или `~/.agents/skills/honestprose` |
| Qoder | Клон в `~/.qoder/skills/honestprose`, приложение — ZIP; см. [Qoder](installation.md#qoder) | `~/.qoder/skills/honestprose` |
| ZCode | Клон в `~/.zcode/skills/honestprose` и обновить список; см. [ZCode](installation.md#zcode) | `~/.zcode/skills/honestprose` |
| Kimi Code CLI | Клон в `~/.kimi-code/skills/honestprose` или `~/.agents/skills/honestprose`; см. [Kimi Code CLI](installation.md#kimi-code-cli) | `~/.kimi-code/skills/honestprose` или `~/.agents/skills/honestprose` |
| Mistral Vibe | Клон в `~/.vibe/skills/honestprose` или `~/.agents/skills/honestprose`; см. [Mistral Vibe](installation.md#mistral-vibe) | `~/.vibe/skills/honestprose` или `~/.agents/skills/honestprose` |

## Остальные агенты

Большинство остальных целей Skills CLI читают общий каталог `~/.agents/skills/` (в проекте — `.agents/skills/`) и не требуют отдельного маршрута: Amp, Cline, Windsurf, Roo Code, Kilo Code, Qwen Code, OpenHands, Pi, Warp, Zed, Goose, MiniMax Code и другие. Для них достаточно универсального клонирования или команды:

```bash
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent <agent> --skill honestprose --yes
```

Нишевые и региональные оболочки (AiderDesk, AstrBot, IBM Bob, CodeArts Agent, CodeBuddy, Codemaker, Cortex Code, Eve, Hermes Agent, Trae, Neovate и другие) не получают отдельных разделов и вживую не проверялись. Их пути и идентификаторы `--agent` не дублируются здесь: авторитетный список из 78 целей — в [`skills@1.13.1/docs/agents.md`](https://unpkg.com/skills@1.13.1/docs/agents.md), который обновляется вместе с CLI.

Если агента нет и там, проверьте, читает ли он `~/.agents/skills/` или `.agents/skills/`: тогда подойдёт [универсальное клонирование](installation.md#универсальное-клонирование).

## Источники путей

- [Claude Code Skills](https://code.claude.com/docs/en/skills)
- [Cursor Skills](https://cursor.com/docs/skills)
- [Codex Skills](https://developers.openai.com/codex/skills)
- [GitHub Copilot: Adding agent skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
- [Gemini CLI: Agent Skills](https://geminicli.com/docs/cli/skills/)
- [OpenCode Skills](https://opencode.ai/docs/skills)
- [Qoder Skills](https://docs.qoder.com/cli/Skills)
- [ZCode Skills](https://zcode.z.ai/en/docs/skill)
- [Kimi Code CLI Agent Skills](https://kimi.com/code/docs/en/kimi-code-cli/customization/skills.html)
- [Mistral Vibe Skills](https://docs.mistral.ai/vibe/code/cli/skills)
- [Skills CLI: Supported agents](https://unpkg.com/skills@1.13.1/docs/agents.md)
- [ChatGPT: Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
- [Claude: Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
