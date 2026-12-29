# Validation journal

This file records local checks and live-evaluation status for the current revision. Raw model responses, sanitized run logs, and generated install payloads are not committed; they remain outside Git and are referenced only when needed.

## Current revision: 2.6.0

- Oracle: `2.6.0-oracle-13`
- Skill payload SHA-256 (`SKILL.md` + `references/patterns.md`): `ff1c811b088408865feb884a3f345a1313653ec7d2605a659ea4dd3c4ea38061`
- Fixtures SHA-256: `b25341d83e1bc579da35b4a08f1ebf02b6e84b4aedc08ecc8986791eaf6a0b35`
- Frozen base commit: `939ad3bce80c7849c98c385b85a24426b23fa52b`
- Expected results per platform/model: 225 (90 trigger + 135 case)
- Release status: 2.6.0 is not tagged or released; the latest published pre-release is v2.5.1.

### Local checks

| Check | Result | Notes |
| --- | --- | --- |
| `python -m py_compile tests/harness.py` | PASS | Syntax check. |
| `python tests/harness.py self-test` | PASS | 70/70 checks on Windows; the NTFS ADS control is excluded on non-Windows hosts. |
| `python tests/harness.py static` | PASS | Frontmatter, SemVer, manifests, links, license, fixture schema, and pinned oracle hash. |
| `python tests/harness.py package` | PASS | ZIP has the `nachisto/` root and exactly six runtime/manifest files; extracted checks pass. |
| `python tests/harness.py measure --tokenizer o200k_base` | PROXY | `tiktoken 0.14.0` proxy, not an exact host tokenizer. |
| `python tests/harness.py export-payload` | PASS | Literal extraction reproduces the current skill snapshot. |
| `git diff --check` | PASS | No whitespace errors. |

The local gate was run on Windows with Python 3.9.25, 3.13.17, and 3.15.2; all checks above passed. A synthetic scorer control verifies evidence hashing and thresholds; it does not perform semantic review and does not represent a model result.

### Live and external checks

| Check | Status | Reason |
| --- | --- | --- |
| Kimi web install and fixture matrix | NOT RUN | Authentication for the current payload was not verified. |
| Mistral web install, save, reload, and fixture matrix | NOT RUN | The current payload was not submitted; earlier transport failures were for older revisions. |
| Claude.ai | NOT RUN | Not part of the current live-test cycle. |
| Dynamic file mode F01/F02 | BLOCKED | No OS-enforced sandbox with network disabled and writes restricted to scratch. |
| Snyk rescan | NOT RUN | The current revision has not been rescanned; old public reports describe older payloads. |
| skills.sh index refresh | NOT RUN | The index may lag behind the repository. |

### History

Validation logs for versions up to 2.5.1 were kept in the repository before the documentation cleanup. They remain available in Git history up to commit `ddb6399`; earlier payload hashes and provider results do not grade the current revision.
