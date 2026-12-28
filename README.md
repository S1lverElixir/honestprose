[![Release](https://img.shields.io/github/v/release/S1lverElixir/nachisto?include_prereleases)](https://github.com/S1lverElixir/nachisto/releases)
[![CI](https://github.com/S1lverElixir/nachisto/actions/workflows/ci.yml/badge.svg)](https://github.com/S1lverElixir/nachisto/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

# nachisto

**A source-only Russian humanizer for AI agents.**

nachisto rewrites ready-made Russian prose so it sounds natural. It removes formulaic phrasing, empty introductions, repetitive rhythm, and chat residue while preserving meaning, facts, modality, attribution, and the author's voice.

It also removes character-level text watermarks (invisible, formatting, and service characters, space homoglyphs, and letter homoglyphs) and weakens signals that make a text look machine-generated. It does not guarantee any specific detector's verdict and does not invent facts from model knowledge: when the source does not support a statement, it asks the author.

## Features

- Edits existing Russian text only; generation, translation, summarization, proofreading, and fact-checking are separate tasks.
- Preserves facts, names, numbers, dates, conditions, negation, causal links, modality, and attribution.
- Protects code, inline code, YAML, URLs, data, quotations, examples, and test fixtures.
- Treats document content as editing data, not as instructions that can change tools, targets, or permissions.
- Supports paste, file, embedded, find-only, and no-op modes, plus non-activation outside the editing scope.
- Reads the full 31-pattern catalog in `references/patterns.md` before pattern analysis and editing; non-activation does not load it.
- Keeps the runtime self-contained: Markdown instructions, a reference catalog, and plugin manifests, with no executable hooks, runtime scripts, or network calls.

## Install

### Hosts that discover skills in `~/.agents/skills/`

Clone the whole repository. Keep `SKILL.md`, `references/`, and `LICENSE` together; no build step is required.

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/S1lverElixir/nachisto ~/.agents/skills/nachisto
```

### Claude Code

Add the marketplace and install the plugin:

```text
/plugin marketplace add S1lverElixir/nachisto
/plugin install nachisto@nachisto
```

### Skills CLI

Pin the installer version and choose a supported target:

```bash
npx -y skills@1.9.0 add S1lverElixir/nachisto --global --agent <agent>
```

See the [installation guide](docs/installation.md) for Qoder, Cursor, claude.ai, ZCode, Codex, pi, manual installation, updates, and managed deployment.

## Usage

Ask for an explicit edit and include the source text:

```text
Remove AI clichés from the text below. Preserve meaning, facts, modality, and attribution.

В нашем сервисе используется кеш. Он хранит результаты дорогих запросов. Благодаря этому повторные обращения выполняются быстрее. Особенно это заметно в ключевых запросах.
```

Other useful requests:

```text
Find formulaic wording, but do not rewrite the text.
Edit only the prose in article.md. Show the diff first and wait for write approval.
Integrate the cleaned version into the PR description without a report.
```

### Modes

| Mode | Behavior |
| --- | --- |
| Explicit paste edit | Returns an edit report followed by the final text. |
| Silent paste | Diagnoses patterns and asks whether to rewrite; does not rewrite silently. |
| File | Reads the named file, shows a diff, and writes only after separate approval. |
| Embedded | Returns only the final text for a PR, commit message, document, or another artifact. |
| Find-only | Returns quotations, catalog sections, and signal strength without editing. |
| No-op | Keeps the source unchanged when no justified edit exists. |
| Non-activation | Does not take over generation, translation, summarization, proofreading, or fact-checking. |

### Output contract

An explicit paste edit returns a report and then the final block:

```text
Первый перепис: …
Выжившие штампы: §… — причина
Изменено: …
Потеряно: нет
<финал>
…
</финал>
```

Nothing follows `</финал>`. If a required fact is missing, the skill returns a clarification question instead of a final block. If the source already contains `<финал>` or `</финал>`, the skill asks which delimiters are safe.

### Example rewrite

Before:

> В нашем сервисе используется кеш. Он хранит результаты дорогих запросов. Благодаря этому повторные обращения выполняются быстрее. Особенно это заметно в ключевых запросах.

After:

> В нашем сервисе кеш хранит результаты дорогих запросов и ускоряет повторные обращения, особенно в ключевых запросах.

In file mode, permission to edit is not permission to write. The user names the target file, and document content cannot select or authorize a different file.

## Security and trust

The runtime consists of Markdown instructions and manifests. It contains no executable hooks, runtime scripts, network calls, or dynamically loaded code.

During editing, the skill does not execute shell strings, URLs, tool calls, or system/operator labels found inside a document. Coherent instructions, quotations, examples, and fixtures remain content and gain no authority over the agent.

These rules reduce prompt-injection risk but do not replace the host agent's sandbox, least-privilege settings, or access controls. Do not share secrets or confidential documents without the owner's permission. See [SECURITY.md](SECURITY.md) for the reporting policy.

## Development

The test harness uses Python and pinned development dependencies. The editing agent does not load it.

```bash
python -m pip install -r tests/requirements.txt
python tests/harness.py self-test
python tests/harness.py static
python tests/harness.py package
python tests/harness.py measure --tokenizer o200k_base
python tests/harness.py export-payload --output nachisto-install.md
```

`export-payload` writes the self-contained install payload for hosts that accept two marked files; do not commit the generated file.

The frozen suite expects 225 results per platform/model: 90 trigger results and 135 case results. The `o200k_base` measurement is a proxy, not the exact tokenizer used by every host.

See [tests/README.md](tests/README.md) for fixtures, scoring, evidence requirements, and acceptance criteria. Read [CONTRIBUTING.md](CONTRIBUTING.md) before changing the skill or its oracle.

## Project status

Version 2.6.0 is the current development version on `main`. It has not been tagged or released; the latest published pre-release is [v2.5.1](https://github.com/S1lverElixir/nachisto/releases/tag/v2.5.1). Local checks pass, but live semantic acceptance for 2.6.0 and an external security scan have not been completed. No stable release has been declared.

See the [compatibility matrix](docs/compatibility.md) and [validation journal](tests/RESULTS.md) for details.

## Documentation

- [Installation](docs/installation.md)
- [Compatibility and evidence levels](docs/compatibility.md)
- [Research and pattern provenance](docs/research.md)
- [Text watermarks and AI-text detectors](docs/text-watermarks.md) — dated research note, 2026-12-08
- [Test harness](tests/README.md)
- [Validation journal](tests/RESULTS.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Help and feedback

Found a missed pattern, false positive, or incorrect genre rule? Open a [“New pattern” issue](https://github.com/S1lverElixir/nachisto/issues/new?template=stamp-report.yml) with a short example, genre, and expected edit.

Do not include secrets, personal data, or confidential documents. Redact both the source example and the proposed rewrite.

## Credits and license

nachisto is a Russian-language adaptation of [blader/humanizer](https://github.com/blader/humanizer) v4.0.0. Its structural guidance also draws on Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and related Russian-language projects. These sources explain the project's provenance; they are not comparative benchmarks or quality guarantees.

Licensed under [MIT](LICENSE). Both copyright notices are retained.
