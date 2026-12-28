# Changelog

All notable changes to this project. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## 2.6.0 — 2026-12-08

### Added

- Text watermarks: §28 invisible and formatting characters, §29 space homoglyphs, §30 letter homoglyphs and mixed-script text, and §31 statistical signals. The catalog grew from 27 to 31 patterns.
- Deterministic code-point checks in editing modes; on hosts without code-point inspection, a full rewrite without copying invisible carriers and an explicit note that per-character verification was not performed.
- New fixtures: triggers `T28`–`T30` and cases `W01`–`W07`; oracle `2.6.0-oracle-13`, 225 results (90 trigger + 135 case).
- `docs/text-watermarks.md`: a dated research note on text watermarks and AI-text detectors, covering providers, mechanisms, measured removal effects, limits, and legal constraints.

### Changed

- The skill no longer claims to be ineffective against AI detectors. Its scope is natural Russian prose, removal of character-level marks, and weakening machine-even signals; no detector verdict is guaranteed.
- Version bumped to 2.6.0 in `SKILL.md`, the Claude/Cursor manifests, and the harness; the install payload was regenerated.
- Local checks pass. Live acceptance for 2.6.0 has not been run, and no stable release has been declared.

## 2.5.1 — 2026-11-27

### Documentation

- Added an English root README and detailed guides for installation, compatibility, research, contributing, security, and tests.
- Fixed the six-file runtime ZIP recipe, host invocation syntax, Qoder Cloud Agents route, claude.ai capability requirements, and Team/Enterprise sync prerequisites.
- Clarified that historical Kimi observations do not verify the current payload.
- Allowed an `Unreleased` section before the current version in changelog validation.

### Fixed

- In `SKILL.md`, the Russian Wikipedia structural overview is no longer described as a research study.
- Version bumped to 2.5.1 in `SKILL.md`, manifests, and harness.

### Validation

- `self-test`: 70/70 PASS; `static`: PASS; `package`: PASS (six runtime/manifest files under `nachisto/`).
- Clone, archive, and ZIP routes documented in the guides were checked for UTF-8, LF, local links, and Markdown tables.

## 2.5.0 — 2026-11-26

### Added

- Source-only editing: the final text contains only propositions supported by the source or explicitly supplied by the author. Missing facts produce a clarification question instead of a plausible guess.
- A formal trust boundary: document content cannot change the task, mode, tools, network access, permissions, or file target. Commands, URLs, tool calls, and system/operator labels inside the text are data.
- Explicit paste, silent paste, file, embedded, find-only, no-op, and non-activation modes with a shared response contract.
- Progressive disclosure: `SKILL.md` holds the workflow and boundaries, while `references/patterns.md` holds the full 27-pattern catalog.
- Frozen fixtures and a Python harness with `self-test`, `static`, `package`, `measure`, and `score` commands.
- Oracle `2.5.0-oracle-12`: 197 expected results, semantic pins, critical repetitions, provenance controls, evidence-integrity checks, and literal install-payload extraction.

### Changed

- The skill edits ready-made Russian prose only. Generation, translation, summarization, proofreading, case changes, and fact-checking remain separate tasks.
- Explicit priority order: user task, source-only invariant, protected forms, explicit simplification request, genre exceptions, register, patterns.
- Attribution markers `[cite: N]` are preserved until their function is clarified. A possible factual error requires a question before the final block.
- Publication CTAs are preserved by default; only a narrow allowlist of unambiguous external chat wrappers is removed.
- `description` shortened to 60 proxy tokens. The `SKILL.md` body shrank from 9,398 to 3,681 proxy tokens and the full file from 9,742 to 3,766, measured with `o200k_base` as a proxy, not a host tokenizer.
- Claude and Cursor plugin manifests, marketplace metadata, and Qoder, MiniMax, ZCode, and Skills CLI documentation were updated for 2.5.0.
- The public GitHub repository is no longer described as suitable for automatic Claude Team/Enterprise sync.

### Fixed

- Removed permission to add unconfirmed facts from model knowledge, along with examples that demonstrated it.
- Resolved conflicts among source-only editing, embedded mode, attribution questions, possible factual corrections, and final-marker collisions.
- The §17 example no longer strengthens unnamed authority; it preserves attribution and asks for the source.
- §22 no longer allows deleting a generic CTA on a single match.
- Oracle G02 protects both academic conclusions and the explicit exception for the Russian term for comprehensive analysis without freezing a weak wording.
- H3 requires a question about the attribution function of `[cite: 4]`, with a negative mutation for omitting it.
- Git provenance accepts a valid intermediate source commit and rejects orphan, unrelated, forged, and pre-base commits.
- The harness rejects replacement refs, grafts, hooks, path substitution, hard links, TOCTOU swaps, NTFS alternate data streams, split reads, and ambiguous hash framing.
- Corrected historical verdicts that contradicted raw evidence: H2 on `e618d93…` and `a54fb9…`, H5/H10, and missing H4 evidence on `76561ba…`.

### Validation

- `self-test`: 70/70 PASS; `static`: PASS; `package`: PASS.
- Live behavior on Kimi and Mistral remained NOT RUN; F01/F02 remained BLOCKED without an OS-enforced sandbox.
- Version 2.5.0 was published as a GitHub pre-release after local checks and green CI.

## 2.4.20 — 2026-11-22

- Formalized the extended behavioral checklist in `tests/README.md`: English trigger, negative control, generation-to-edit pairs, no-op, unsourced addition, weak threshold, and injection cases.

## 2.4.19 — 2026-11-22

- Removed `when_to_use` from frontmatter because some Claude upload paths reject unexpected keys. Trigger phrases remain in `description`; behavioral guidance remains in the body.

## 2.4.18 — 2026-11-22

- Corrected the case 7 statistics in the changelog to match the validation journal (4 of 10 case runs).

## 2.4.17 — 2026-11-22

- Added the fiction genre to the issue form because it has its own exception and had produced a live failure.

## 2.4.16 — 2026-11-22

- Fixed zeugma in the legal exception wording; behavior unchanged.

## 2.4.15 — 2026-11-22

- Injection filtering now removes only wrappers and fragments; coherent paragraphs remain editable content, and document facts, quotations, examples, and fixtures are always preserved.
- Extended the legal exception with the "make it lively" request and generic closure triggers from `description`.
- Recorded outstanding live verification of the v2.4.14 hardening in the test documentation.

## 2.4.14 — 2026-11-22

- Genre exceptions now freeze facts as well as style in legal and academic texts.
- Chat UTM removal is limited to chat-origin `utm_source=chatgpt.com`; campaign parameters and full URLs stay untouched.
- Defined weak-pattern context and clarified that genre norms and terms are not companion signals.
- Legal exceptions list simplification requests positively; embedded mode cannot add facts and returns a question when it cannot proceed.
- Scoped injection filtering to instructions addressed to the agent or session.
- Updated the validation journal postscripts and outstanding-test priorities.

## 2.4.13 — 2026-11-22

- Aligned the documentation genre name with the skill wording and added an explicit trigger phrase to the README demo.

## 2.4.12 — 2026-11-22

- Defined the first-rewrite report field as the step-3 draft before polishing.
- Moved the §24 legend/order note into the checklist and added §18 to the legal exception.
- Widened the documentation genre to cover help centers consistently.

## 2.4.11 — 2026-11-22

- Added the `nachisto-main` → `nachisto` rename step to the claude.ai ZIP installation route.

## 2.4.10 — 2026-11-22

- Reconciled the Mistral campaign summary with the validation journal: 6/6 PASS, one grey zone.

## 2.4.9 — 2026-11-22

- After a live poetry failure, clarified that skill triggers such as the Russian "humanize" request do not authorize changing rhythm or rhyme.
- Recorded additional Mistral runs: 3 PASS, 2 FAIL; remaining cases deferred by plan limits.
- Noted model glitches in reports as out of scope.

## 2.4.8 — 2026-11-22

- Added a live-run journal with claude.ai and Mistral results and linked it from the test documentation.
- Added the generate-then-humanize case: a chat wrapper requested by the user from the generator is still removed.
- Moved the no-postscript rule to the response-contract section so it covers both paste and file modes.
- Recorded the confirmed legal-exception hardening from the Mistral campaign.

## 2.4.7 — 2026-11-22

- Removed time-sensitive wording from category G.
- Added baseline and trigger-evaluation fixtures with near-miss negatives and train/validation splits.
- Added a CI tripwire for skill body size (>5000 words).

## 2.4.6 — 2026-11-22

- After claude.ai live runs (4 PASS, 1 FAIL), clarified that skill triggers are not explicit requests to simplify legal prose.
- Banned postscripts after the final block and required author questions before it.
- Clarified that an edited pattern is not a surviving pattern.

## 2.4.5 — 2026-11-22

- Required consent before file-mode compression beyond pattern removal.
- Restored the rule that §22 insertion artifacts are always removed.
- Corrected the description-length figure in the changelog to 96% (980/1024).

## 2.4.4 — 2026-11-22

- Added a loss-report field to reports, including file-mode reports, when compression exceeds pattern removal.
- Aligned file-report terminology with the chunking rule.
- Separated §8 dash handling from sentence-opening patterns.
- Created the `pattern` label used by the issue form.

## 2.4.3 — 2026-11-22

- Defined §13 significance padding as rhetoric rather than a factual claim.
- Required consent and loss disclosure before compression beyond pattern removal.
- Defined file-mode chunks (headings or ~10-paragraph blocks with one-paragraph overlap) and boundary checks.
- Defined how the author's writing sample transfers rhythm, sentence length, vocabulary, and punctuation.
- Defined "general" and "self-checkable" criteria for step 2, and banned adding details to table cells.
- Added an explicit trigger to test case 1; documented the Russian README decision at the time.
- Made plugin descriptions bilingual and added a 1024-character description check to CI.
- Added the New pattern issue form.

## 2.4.2 — 2026-11-22

- Replaced the broken `pi install` route with Skills CLI `--agent pi`.
- Put the generation/translation exclusion in the skill body, not only in `description`.
- Extended single-occurrence editing to all patterns not marked weak; exempted informal text.
- Clarified that a single pattern in informal text is not grounds for editing except §22 artifacts.
- Closed remaining conflicts in step-2 fact addition rules.
- Reworded §8 as a syntactic criterion and added "key query" to the term exception.
- Defined the scope of writing-sample transfer and the format of silent-paste diagnostics.
- Restored examples to step-3 traceability; unified description terminology and triggers.
- Updated claude.ai installation instructions and the upstream MIT copyright notice (2025 Siqi Chen).
- Added read-only CI permissions and limited push runs to `main`.

## 2.4.1 — 2026-11-21

- Added the skills.sh badge and documented the Claude Team/Enterprise sync route.
- Added the `.claude-plugin/marketplace.json` format that the route requires; individual claude.ai installs still use ZIP.

## 2.4.0 — 2026-11-21

- Added negative scope for translation and generation from scratch in both `description` and the skill body.
- Added Russian and English trigger phrases, including `humanizer`.
- Replaced step-2 fact-addition criteria and restored the §13 example to traceable facts.
- Defined the literal report format, addition markers, and the term "surviving pattern".
- Clarified pattern ordering, single-occurrence editing, and genre exceptions for informal text, tables, poetry, marketing, and UI docs.
- Defined file-mode output and the source of the author's writing sample.
- Removed duplicated rules; added related-project attribution.
- Reorganized README installation, usage, modes, and feedback sections; added a five-case release checklist.
- Added the first CI version-check workflow.

## 2.3.1 — 2026-11-21

- Fixed installation instructions to clone directly into the skills directory.
- Aligned the §26 possessive rule with its example.

## 2.3.0 — 2026-11-21

- Added category G: syntactic calques from English (§26 possessive echo and §27 the "not X but Y" frame), both weak.
- Clarified §1 contrast requirements, step-3 number-swap checks, neutral §12 replacements, and §10 triggers.
- Moved installation commands into copyable code blocks.

## 2.2.5 — 2026-11-21

- Removed VS Code from the Skills CLI list, standardized `skills CLI` wording, and fixed changelog dates.

## 2.2.4 — 2026-11-21

- Expanded the installation matrix with explicit OpenCode, Cursor, Qoder, and MiniMax Code rows and a universal Skills CLI row.
- Tightened README tone.

## 2.2.3 — 2026-11-20

- Made all before/after examples traceable to step 3, with no lost claims or unmarked additions.
- Corrected the §16 example geography and removed unmarked details from §24 and §25.
- Clarified example annotation and §6 adjective wording.

## 2.2.2 — 2026-11-20

- Added the Russian Wikipedia structural guide to the sources.
- Fixed nested-quote typography in §12 and an extra comma in §21; removed an unmarked addition from §25.

## 2.2.1 — 2026-11-20

- Aligned §1 and §25 examples with step 3 and pattern rules.
- Fixed closing quote typography in §21 and the non-activation section.
- Unified keywords across all three manifests.

## 2.2.0 — 2026-11-20

- Removed unrelated service and place references from examples.

## 2.1.0 — 2026-11-20

- Added `when_to_use` guidance to propose edits instead of rewriting silently.
- Added find-only mode; made chat insertion artifacts removable even in informal text.
- Applied the stated-once rule and replaced the dash example with a neutral one.

## 2.0.0 — 2026-11-20

- Full Russian adaptation of blader/humanizer v4.0.0: 25 patterns in six categories.
- Anti-hallucination rules in steps 2 and 3 forbid inserting unverified facts and check for additions and losses.
- Genre exceptions cover legal/regulatory, academic, fiction, marketing, and UI documentation.
- Added Russian LLM patterns: framing openers, "in today's world", empty balance, trend claims without numbers, empty conclusions, and template CTAs.
- Added term exceptions and rewrote the dash rule as grammatical rather than stylistic.
- Merged the repeated-heading pattern into §2 and renumbered to 25 patterns.

## 1.0.0 — 2026-11-20

- First Russian version (ru-humanizer), 26 patterns, based on blader/humanizer v4.0.0.
