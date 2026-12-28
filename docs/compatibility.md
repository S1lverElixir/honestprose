[Compatibility](compatibility.md) | [Back to README](../README.md)

# Compatibility and evidence

A documented installation route is not the same as verified runtime behavior. This matrix records what has been checked for nachisto 2.6.0.

## Evidence levels

| Level | Meaning |
| --- | --- |
| A | Live installation and behavior verified in a named version and environment. |
| B | Offline package smoke test passed: layout, contents, and extracted checks. |
| C | Official documentation plus static route or structure checks; live behavior not verified. |
| D | Not verified. |

A historical A for an older version does not imply A for the current version. Results apply only to the exact payload hash and environment recorded in the validation journal.

## Current matrix

| Route or platform | Install/package evidence | Live 2.6.0 behavior |
| --- | --- | --- |
| Portable package | B | D — package smoke does not evaluate model output |
| Generic `~/.agents/skills/` clone | B — package structure | D |
| Claude Code marketplace | C — official docs and static manifests | D |
| claude.ai custom skill ZIP | C — official docs, ZIP layout, description limit | D |
| Claude Desktop custom skill upload | D — standalone upload not confirmed | D |
| Claude Desktop plugin-bundled skill | C — official plugin docs | D |
| Cursor standalone skill | C — official docs and user path | D |
| Cursor local plugin | C — root single-skill plugin structure | D |
| Qoder CLI and IDE | C — official paths and reload behavior | D |
| Qoder app upload | C — official ZIP/`.skill`/`SKILL.md` route | D |
| Qoder Cloud Agents package | C — official package route | D |
| MiniMax Code through Skills CLI | C — target listed by `skills@1.9.0` | D |
| ZCode | C — official path and refresh action | D |
| Codex and pi through Skills CLI | C — targets listed by `skills@1.9.0` | D |
| Mistral web skill editor and Vibe | D | D — not run for 2.6.0 |
| Kimi web | D | D — authentication not verified |
| Other agents | D — target- and host-dependent | D |
| Claude Team/Enterprise GitHub sync | D — public repository is unsuitable | D |

## Current blockers

Live acceptance for 2.6.0 is not complete:

- **Mistral web:** the 2.6.0 payload has not been installed, saved, reloaded, or run through the fixture matrix. Earlier browser-transport failures do not grade the current version.
- **Kimi web:** authentication and capacity were not verified, so the current payload was not submitted.
- **Dynamic file mode:** F01/F02 require an OS-enforced sandbox with no network and writes restricted to scratch. That environment is unavailable, so those tests remain **BLOCKED**. The working repository and user files are not used as a test range.
- **External scans and directory indexes:** the current revision has not been rescanned by Snyk or re-indexed by skills.sh. Publication of a pre-release does not prove that an external index or scan has refreshed.

## What this matrix does not claim

- It does not claim that every listed platform has been tested live.
- It does not convert a documented CLI target into host compatibility.
- It does not treat historical payloads as evidence for the current revision.
- It does not treat offline evidence integrity as semantic review.
- It does not authorize a stable release while live acceptance remains incomplete.

Generate the current install payload from a checkout with `python tests/harness.py export-payload --output nachisto-install.md`.

## Release status

Version 2.6.0 is in `main` but has not been tagged or released. The latest published pre-release is [v2.5.1](https://github.com/S1lverElixir/nachisto/releases/tag/v2.5.1). See [tests/RESULTS.md](../tests/RESULTS.md) for the current validation journal and [tests/README.md](../tests/README.md) for acceptance criteria.
