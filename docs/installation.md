[Назад к README](../README.md)

# Установка

HonestProse — это Agent Skill в виде каталога. Устанавливайте весь каталог, а не только `SKILL.md`, потому что workflow редактирования читает `references/patterns.md`.

У скилла нет runtime-зависимостей. Для клонирования и архивных маршрутов нужен Git, для тестового harness — Python 3.11 или новее (локально проверено на 3.13, CI проверяет 3.11 и 3.15), для зафиксированного Skills CLI — Node.js 22.20.0 или новее (требование CLI; подходят LTS 24/26).

Команды ниже даны для POSIX-шелла (bash, zsh). В PowerShell замените `~` на `$HOME`, `mkdir -p` на `New-Item -ItemType Directory -Force`, а `cp -R` на `Copy-Item -Recurse`; пример для универсального маршрута приведён ниже.

## Выбор маршрута

| Платформа или агент | Рекомендуемый маршрут | Доказательства |
| --- | --- | --- |
| ChatGPT web и ChatGPT desktop | Загрузить ZIP из шести файлов через **Plugins → Skills → Add → Upload from your computer** | Официальный маршрут загрузки; зависит от тарифа и настроек workspace; живое поведение 2.6.0 не проверялось |
| Claude Code | Плагин из маркетплейса или клон в `~/.claude/skills/honestprose` | Официальный маршрут плагина и официальный путь скилла; живое поведение 2.6.0 не проверялось |
| claude.ai | Загрузить ZIP из шести файлов: **Plugins → Add → Upload plugin** | Официальный маршрут загрузки; живое поведение 2.6.0 не проверялось |
| Claude Desktop | Плагин из маркетплейса или организации; standalone-загрузка не подтверждена | Официальная документация плагинов; живое поведение 2.6.0 не проверялось |
| Cursor | Клонировать в `~/.agents/skills/honestprose` (общий путь для Cursor Agents Window и Terminal UI) или `~/.cursor/skills/honestprose` | Официальные пути Cursor; живое поведение 2.6.0 не проверялось |
| Codex CLI и IDE | Клонировать в `~/.agents/skills/honestprose` или поставить через Skills CLI | Официальный пользовательский путь Codex; живое поведение 2.6.0 не проверялось |
| GitHub Copilot | Клонировать в `~/.copilot/skills/honestprose` или `~/.agents/skills/honestprose` | Официальный путь; живое поведение 2.6.0 не проверялось |
| Gemini CLI | Клонировать в `~/.gemini/skills/honestprose` или `~/.agents/skills/honestprose` | Официальный путь; живое поведение 2.6.0 не проверялось |
| OpenCode | Клонировать в `~/.config/opencode/skills/honestprose` или `~/.agents/skills/honestprose` | Официальный путь; живое поведение 2.6.0 не проверялось |
| Qoder CLI или IDE | Клонировать в `~/.qoder/skills/honestprose` | Официальный путь; живое поведение 2.6.0 не проверялось |
| Qoder app | Загрузить ZIP из шести файлов | Официальный маршрут загрузки; живое поведение 2.6.0 не проверялось |
| Qoder Cloud Agents | Загрузить ZIP из шести файлов через Skills API | Официальный маршрут API; живое поведение 2.6.0 не проверялось |
| ZCode | Клонировать в `~/.zcode/skills/honestprose` и обновить список | Официальный путь; живое поведение 2.6.0 не проверялось |
| Kimi Code CLI | Клонировать в `~/.kimi-code/skills/honestprose` или `~/.agents/skills/honestprose` | Официальный путь; живое поведение 2.6.0 не проверялось |
| Mistral Vibe | Клонировать в `~/.vibe/skills/honestprose` или `~/.agents/skills/honestprose` | Официальный путь; живое поведение 2.6.0 не проверялось |
| Другие агенты и CLI-цели | Зафиксированный `skills` CLI или ручной клон по [таблице платформ](platforms.md) | Цели задокументированы в `skills@1.13.1`; поведение платформ не проверялось |

Значение уровней доказательств объяснено в [матрице совместимости](compatibility.md).

## ChatGPT web

ChatGPT умеет работать с Agent Skills в веб-версии и приложении, но устанавливает их не через файловую систему, а через загрузку в интерфейсе. По [справке OpenAI](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) Skills доступны на подходящих тарифах (в справке указаны Business, Enterprise, Healthcare и Edu) и зависят от настроек рабочего пространства; если раздела Skills нет, значит тариф или администратор workspace его не включил.

1. Соберите ZIP из шести файлов командой из [раздела claude.ai](#claudeai) — папка верхнего уровня должна называться `honestprose/`.
2. В ChatGPT откройте боковую панель **Plugins**.
3. В **Plugin Directory** выберите вкладку **Skills**.
4. Нажмите **Add → Upload from your computer** и выберите `honestprose.zip`.
5. Дождитесь проверки архива. Если скилл получил статус **Needs Review**, откройте его и подтвердите использование; статус **Blocked** означает, что загрузка отклонена.
6. После установки просто попросите «Убери ИИ-штампы из текста ниже…» и вставьте текст: ChatGPT подключает установленный скилл автоматически, когда задача совпадает с его описанием.

Если в вашем интерфейсе нет загрузки, доступны **Add → Create with chat** и **Create with editor**; набор пунктов зависит от тарифа и rollout. Для точной версии из репозитория используйте ZIP: он сохраняет `references/patterns.md` рядом с `SKILL.md`.

Загруженный скилл проходит автоматическую проверку OpenAI; она не заменяет вашу проверку источника. Не загружайте в ChatGPT секретные документы и не указывайте персональные данные в примерах.

Источники: [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), [Skills в документации OpenAI](https://learn.chatgpt.com/api/docs/guides/tools-skills).

## Claude Code

Добавьте репозиторий как маркетплейс и установите плагин:

```text
/plugin marketplace add S1lverElixir/honestprose
/plugin install honestprose@honestprose
```

Маркетплейс описан в `.claude-plugin/marketplace.json`. Манифест плагина указывает на корень репозитория через `skills: ["./"]`.

Если команда `/plugin` недоступна, обновите Claude Code и проверьте актуальную [документацию плагинов](https://code.claude.com/docs/en/plugins). Если после установки плагин просит перезагрузку, выполните `/reload-plugins`.

Можно обойтись без плагина и установить скилл как личный:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/S1lverElixir/honestprose ~/.claude/skills/honestprose
```

Личный скилл доступен как `/honestprose`; плагин — как `/honestprose:honestprose`.

## claude.ai

Создайте ZIP ровно с одним каталогом верхнего уровня `honestprose/`:

```bash
git clone https://github.com/S1lverElixir/honestprose honestprose
git -C honestprose archive --format=zip --prefix=honestprose/ -o ../honestprose.zip \
  HEAD SKILL.md LICENSE references/patterns.md \
  .claude-plugin/plugin.json .claude-plugin/marketplace.json .cursor-plugin/plugin.json
```

В архиве не должно быть документации репозитория, тестов, метаданных Git или обёртки `honestprose-main/`. Имя папки должно совпадать с именем скилла.

В claude.ai откройте **Plugins → Add → Upload plugin** (или сразу `claude.ai/plugins`) и загрузите ZIP; скилл появится в разделе **Your plugins**. Если в боковой панели ещё виден **Customize**, можно загрузить через **Customize → Skills → + → Create skill → Upload a skill**. В Team/Enterprise владелец включает **Plugins and skills** и **Cloud code execution and file creation**; в личных планах нужно включить выполнение кода и создание файлов.

Claude Desktop: отдельная загрузка пользовательского ZIP официальной справкой не описана — используйте плагины (в том числе из маркетплейса организации) в чате/Claude Desktop. Актуальные шаги — в [справке Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

Источники: [Use skills in claude.ai](https://support.claude.com/en/articles/12512180-use-skills-in-claude), [Create custom skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills).

## Cursor

Cursor (Agents Window) читает `~/.cursor/skills/` и `~/.agents/skills/`, а Terminal UI — `~/.grok/skills/` и `~/.agents/skills/`. Общий каталог для обеих поверхностей — `~/.agents/skills/`:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/S1lverElixir/honestprose ~/.agents/skills/honestprose
```

Если нужен только Cursor Agents Window, можно использовать и `~/.cursor/skills/honestprose`; для проекта подойдут `.agents/skills/honestprose/` или `.cursor/skills/honestprose/`. Для Cloud Agents личные скиллы из `~/.agents/skills/` не копируются: положите скилл в проектный `.agents/skills/honestprose/` в репозитории.

Cursor находит скиллы при запуске. Откройте **Customize → Skills** или введите `/honestprose` в чате агента.

В репозитории также есть `.cursor-plugin/plugin.json`. Cursor считает корневой `SKILL.md` плагином из одного скилла, если нет каталога `skills/` или поля `skills` в манифесте. Локальное поведение плагина для 2.6.0 вживую не проверялось.

Источники: [Cursor Skills](https://cursor.com/docs/skills), [Cursor Plugins](https://cursor.com/docs/reference/plugins).

## Codex CLI и IDE

Codex ищет пользовательские скиллы в `~/.agents/skills/`, проектные — в `.agents/skills/` (от текущего каталога до корня репозитория), администраторские — в `/etc/codex/skills/`. Старый `$CODEX_HOME/skills/` (обычно `~/.codex/skills/`) остаётся legacy-совместимостью.

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/S1lverElixir/honestprose ~/.agents/skills/honestprose
```

Или установите через Skills CLI целью `codex` — скилл тоже окажется в `~/.agents/skills/honestprose`:

```bash
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent codex --skill honestprose --yes
```

Если в вашей сборке Codex доступен встроенный `$skill-installer`, он может поставить скилл в `$CODEX_HOME/skills/` (legacy-путь); предпочтительнее `~/.agents/skills/`. После установки начните новый ход или перезапустите сессию, чтобы Codex увидел скилл.

Источники: [Skills в Codex](https://developers.openai.com/codex/skills), [пример skill-installer](https://github.com/openai/codex/blob/main/codex-rs/skills/src/assets/samples/skill-installer/SKILL.md).

## GitHub Copilot

GitHub Copilot ищет личные скиллы в `~/.copilot/skills/` и `~/.agents/skills/`:

```bash
mkdir -p ~/.copilot/skills
git clone https://github.com/S1lverElixir/honestprose ~/.copilot/skills/honestprose
```

Для конкретного репозитория положите скилл в `.github/skills/honestprose/`, `.claude/skills/honestprose/` или `.agents/skills/honestprose/`. Набор доступных поверхностей зависит от клиента: Copilot CLI, cloud agent, code review и IDE могут читать разные каталоги.

Если в вашем GitHub CLI доступна команда `gh skill`, ей можно искать, устанавливать и обновлять скиллы; синтаксис смотрите в документации GitHub CLI. Альтернатива — цель `github-copilot` в Skills CLI.

Источник: [Добавление agent skills для GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills), [Agent skills в GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills).

## Gemini CLI

Gemini CLI читает пользовательские скиллы из `~/.gemini/skills/` и `~/.agents/skills/`:

```bash
mkdir -p ~/.gemini/skills
git clone https://github.com/S1lverElixir/honestprose ~/.gemini/skills/honestprose
```

Для проекта используйте `.gemini/skills/honestprose/` или `.agents/skills/honestprose/`. При активации скилла Gemini CLI показывает запрос подтверждения (consent prompt).

Источник: [Agent Skills в Gemini CLI](https://geminicli.com/docs/cli/skills/).

## OpenCode

OpenCode читает пользовательские скиллы из `~/.config/opencode/skills/` и совместимого `~/.agents/skills/`:

```bash
mkdir -p ~/.config/opencode/skills
git clone https://github.com/S1lverElixir/honestprose ~/.config/opencode/skills/honestprose
```

Для проекта используйте `.opencode/skills/honestprose/` или `.agents/skills/honestprose/`. OpenCode также ищет совместимые скиллы в `~/.claude/skills/` и `.claude/skills/`.

Источник: [Skills в OpenCode](https://opencode.ai/docs/skills/).

## Qoder

### CLI и IDE

Клонируйте в пользовательский каталог скиллов Qoder:

```bash
mkdir -p ~/.qoder/skills
git clone https://github.com/S1lverElixir/honestprose ~/.qoder/skills/honestprose
```

Qoder CLI загружает новые скиллы при запуске. В уже открытой сессии выполните:

```text
/skills reload
/skills
```

Qoder IDE требует перезапуска. Введите `/` в чате и найдите `honestprose`.

Источники: [Qoder CLI Skills](https://docs.qoder.com/cli/Skills), [Qoder IDE Skills](https://docs.qoder.com/extensions/skills).

### Qoder app

Соберите ZIP, описанный в [разделе claude.ai](#claudeai), затем откройте **Extensions → Skills → Add Skills → Upload Skill**. Загружайте по одному файлу ZIP, `.skill` или `SKILL.md` за раз; каталоги загрузить напрямую нельзя. Используйте ZIP, чтобы в архив попал `references/patterns.md`.

Qoder также находит скиллы в `~/.agents/skills`. После установки убедитесь, что `honestprose` появился в разделе **Installed**, затем вызовите его через `/` и запустите небольшую проверку.

Источник: [Qoder Skills](https://docs.qoder.com/qoder/skills).

### Qoder Cloud Agents

Cloud Agents принимает ZIP или multipart-дерево файлов с одним каталогом верхнего уровня `honestprose/`. Соберите архив из шести файлов, описанный в [разделе claude.ai](#claudeai), затем загрузите его через Cloud Agents Skills API:

```bash
curl -X POST https://api.qoder.com/api/v1/cloud/skills \
  -H "Authorization: Bearer $QODER_ACCESS_TOKEN" \
  -F "files=@honestprose.zip"
```

Привяжите полученный ID скилла к агенту через Cloud Agents API. Доступ может требовать раннего доступа; живое поведение 2.6.0 не проверялось. Архив и распакованное содержимое должны быть не больше 50 МБ каждый.

Источник: [Qoder Cloud Agents Skills](https://docs.qoder.com/cloud-agents/skills).

## ZCode

Клонируйте в пользовательский каталог скиллов ZCode:

```bash
mkdir -p ~/.zcode/skills
git clone https://github.com/S1lverElixir/honestprose ~/.zcode/skills/honestprose
```

Откройте **Settings → Skills**, нажмите **Refresh** и убедитесь, что скилл включён. ZCode документирует `~/.zcode/skills/` и проектный `.zcode/skills/`; он также поддерживает `.agents/skills`, но глобальный маршрут `~/.agents/skills/` отдельно не подтверждён.

Источник: [ZCode Skills](https://zcode.z.ai/en/docs/skill).

## Kimi Code CLI

Kimi Code CLI ищет пользовательские скиллы в `$KIMI_CODE_HOME/skills/` (по умолчанию `~/.kimi-code/skills/`) и `~/.agents/skills/`:

```bash
mkdir -p ~/.kimi-code/skills
git clone https://github.com/S1lverElixir/honestprose ~/.kimi-code/skills/honestprose
```

Для проекта используйте `.kimi-code/skills/honestprose/` или `.agents/skills/honestprose/`.

Источник: [Agent Skills в Kimi Code](https://kimi.com/code/docs/en/kimi-code-cli/customization/skills.html).

## Mistral Vibe

Vibe читает пользовательские скиллы из `~/.vibe/skills/` и `~/.agents/skills/`:

```bash
mkdir -p ~/.vibe/skills
git clone https://github.com/S1lverElixir/honestprose ~/.vibe/skills/honestprose
```

Для проекта пути `.vibe/skills/honestprose/` и `.agents/skills/honestprose/` подхватываются только в доверенном рабочем каталоге. Если Vibe уже запущен, выполните `/reload`, чтобы увидеть новый скилл.

Источник: [Skills в Mistral Vibe](https://docs.mistral.ai/vibe/code/cli/skills).

## Универсальное клонирование

Для агентов, которые ищут пользовательские скиллы в `~/.agents/skills/`:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/S1lverElixir/honestprose ~/.agents/skills/honestprose
```

В PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
git clone https://github.com/S1lverElixir/honestprose "$HOME\.agents\skills\honestprose"
```

Итоговая структура должна содержать:

- `SKILL.md`
- `references/patterns.md`
- `LICENSE`
- `.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `.cursor-plugin/plugin.json`

Не устанавливайте в каталог, где уже лежат посторонние файлы. Для управляемых развёртываний фиксируйте проверенный релиз или коммит вместо отслеживания движущейся ветки.

## Skills CLI

Версия установщика зафиксирована, чтобы команда не менялась молча:

```bash
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent <agent> --skill honestprose --yes
```

Примеры:

```bash
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent claude-code --skill honestprose --yes
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent codex --skill honestprose --yes
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent github-copilot --skill honestprose --yes
npx -y skills@1.13.1 add S1lverElixir/honestprose --global --agent opencode --skill honestprose --yes
```

CLI по умолчанию отправляет анонимную телеметрию использования; при необходимости её можно отключить переменной `DISABLE_TELEMETRY=1` или `DO_NOT_TRACK=1`.

Краткая сводка маршрутов — в [поддерживаемых платформах](platforms.md), полный список целей и путей — в исходной документации [`skills@1.13.1`](https://unpkg.com/skills@1.13.1/docs/agents.md). Документированная цель CLI доказывает наличие маршрута установки, а не живую совместимость HonestProse с этим агентом или платформой.

Справка CLI: [skills.sh/docs/cli](https://www.skills.sh/docs/cli).

## Другие агенты и платформы

Если вашего агента нет в разделах выше, проверьте [таблицу популярных платформ](platforms.md) и полный список целей `skills@1.13.1` по ссылке из неё. Если приложение читает `~/.agents/skills/`, подойдёт универсальный маршрут из начала страницы.

## Ручное копирование

Скопируйте весь каталог репозитория в пользовательский каталог скиллов агента:

```bash
git clone https://github.com/S1lverElixir/honestprose honestprose
mkdir -p ~/.agents/skills
cp -R ./honestprose ~/.agents/skills/honestprose
```

Используйте этот маршрут только если приложение документирует этот каталог. Держите все runtime-файлы вместе и не перезаписывайте постороннее содержимое.

## Проверка установки

1. Убедитесь, что агент или приложение показывает `honestprose` и его описание.
2. Используйте ручной вызов в агенте: `/honestprose` для отдельных скиллов, `/honestprose:honestprose` для плагина Claude Code или `$honestprose` для ZCode (в ChatGPT и Claude Code с плагином вызов зависит от поверхности).
3. Вставьте короткий текст с явной просьбой, например «Убери ИИ-штампы из текста ниже…», и проверьте, что в ответе есть итоговый блок.
4. Убедитесь, что просьба сгенерировать или перевести текст не активирует хуманайзер.

Успешное обнаружение скилла не доказывает семантическое качество. Для живой приёмки нужна замороженная матрица фикстур на установленном payload; см. [tests/README.md](../tests/README.md).

## Обновление

Для установки клонированием:

```bash
git -C ~/.agents/skills/honestprose pull --ff-only
```

Замените путь на нужный (`~/.claude/skills/honestprose`, `~/.cursor/skills/honestprose`, `~/.qoder/skills/honestprose`, `~/.zcode/skills/honestprose`, `~/.config/opencode/skills/honestprose` и т. д.; универсальный путь — `~/.agents/skills/honestprose`). Установки из маркетплейса и CLI обновляются приложением или переустановкой скилла. Зафиксированный CLI также предоставляет `skills check`, `skills update` и `skills install`; сверяйтесь с актуальной справкой команд, прежде чем использовать их в автоматизации.

Всегда проверяйте версию в `SKILL.md` и манифестах плагинов после обновления. Автоматические фоновые обновления не обещаются.

## Управляемое развёртывание и Team/Enterprise

Это публичный репозиторий. Он не подходит для **Sync from GitHub** в Claude Team/Enterprise, который требует приватного или внутреннего репозитория на github.com. Для plugin marketplaces должны быть включены **Plugins and skills** (ранее Skills), а для плагинов в чате — **Cloud code execution and file creation**; Cowork включать не обязательно. Также нужны установленное приложение Claude GitHub App, доступ администратора репозитория, роль организации Owner/Primary Owner или пользовательская роль Enterprise с правом управления библиотекой и одобренное разрешение **Webhooks (Read & Write)**. Автоматическая синхронизация запускается при вливании pull request в ветку по умолчанию (с повышением версии или без него) и при прямом push в неё после настройки webhook; изменения в других ветках её не запускают. Ручная **Re-sync** — отдельное действие.

Для управляемого распространения используйте проверенную внутреннюю копию, зафиксированный коммит или одобренный организацией релизный архив. Не считайте, что каждый push обновляет каждого установленного агента.

Источник: [Manage plugins for an organization](https://support.claude.com/en/articles/13837433-manage-plugins-for-your-organization).
