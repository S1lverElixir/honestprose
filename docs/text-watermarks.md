# Text watermarks, provenance, and AI-text detectors

Snapshot: 2026-12-08. Scope: text only. Image, audio, video, and file-metadata marking are covered only where they are confused with text marking.

Status: dated research note, not a product guarantee. It separates what can be removed deterministically, what can only be weakened, and what cannot be verified at all today.

## Summary for this skill

- AI text carries two very different kinds of mark. Character-level carriers (invisible characters, tag-block characters, space and letter homoglyphs, private-use characters) are removable by construction. Statistical token watermarks cannot be removed by editing; they can only be diluted.
- Every major provider that marks text in 2026 uses a statistical method, not hidden characters. Anthropic, Google, and Mistral say so explicitly; OpenAI says textGrain "does not add hidden characters, invisible spaces, or unusual punctuation".
- No provider offers a public checker for plain text. Detection of free-form text is limited to approved organisations, so "bypass every detector" cannot even be measured against the detectors that matter.
- Classifier detectors (GPTZero, Copyleaks, Originality, Turnitin, Pangram) do not read watermarks at all. They score style, and that is the layer this skill's pattern work targets.
- Practical outcome: this skill can clean the character layer and reduce stylistic signals. It cannot certify the removal of a provider watermark, and it should not promise that.
- Vendor verification tools: degradation is publicly documented by OpenAI, Mistral, and Anthropic (full rewrite); Google's scheme has research attacks (watermark stealing); Turnitin does not AI-score Russian at all; no provider offers a public plain-text checker.

## 1. What is actually present in AI text

| Layer | Carriers | Where it really comes from | Deterministic removal? |
| --- | --- | --- | --- |
| Character-level | Cf-format characters (U+200B, U+200C, U+200D, U+2060, U+FEFF, U+180E, U+200E/200F, U+202A–202E, U+2066–2069, U+2061–2064, U+034F, U+00AD), variation selectors U+FE00–FE0F and U+E0100–E01EF, tag block U+E0000–U+E007F, private-use U+E000–U+F8FF and planes 15–16, non-ASCII spaces, homoglyphs | Training artefacts, copy-paste from web apps, chat citation markup, third-party "humanizer" tools, occasional model bugs | Yes: deleting or normalising the code points removes the carrier |
| Statistical token watermark | A secret-key bias in token sampling (green/red lists, tournament or entropy-weighted sampling) | Generation-time, by the provider | No: the mark is the wording itself |
| File provenance | C2PA Content Credentials, EXIF/XMP, Office `docProps`, PDF `/Producer` and C2PA manifests | Export or download from an AI product | Not by a text editor; needs file-level processing |
| Visible labels and chat artefacts | "AI generated" notices, chat wrappers (`Отличный вопрос`, `turn0search…`, `utm_source=chatgpt.com`, citation markers) | Product UI, regional law, web copy | Editorially, yes — but a legally required label is not an artefact |

The character layer is the only layer a text skill can remove reliably. UTS #39 (Unicode Security Mechanisms) defines the confusables and mixed-script checks that make homoglyph cleanup principled rather than cosmetic.

## 2. Providers as of December 2026

A third-party tracker that reads provider pages directly lists 17 providers and 61 model rows (checked 2026-11-27, Microsoft 2026-12-07, Amazon 2026-12-02). The table below summarises it and the primary pages behind it.

| Provider | Text mark | Method | Default / coverage | Detection access |
| --- | --- | --- | --- | --- |
| Anthropic (Claude) | Yes | SynthID-Text family; "nothing is added to the text and there are no hidden characters" | On, worldwide, all listed Claude models; older models may not carry it reliably if temperature or top-p/top-k are changed | Private preview for regulators, media, researchers, schools, EU civil society |
| Google (Gemini) | Yes | SynthID-Text | On in Gemini app and web since 2024-05-14; API text watermarked per Google staff (not in public docs) | Public SynthID Detector covers images, video, audio only |
| OpenAI | Yes | textGrain, entropy-calibrated statistical mark | ChatGPT and Codex in the EU; API opt-in worldwide | Approved researchers and expert organisations only |
| xAI (Grok) | Yes | SynthID Text | Docs list opt-in for seven API models with an `x-watermark` response header; press reports of default-on from 2026-11-07 conflict with a 2026-12-05 check that found text off | Detection API by application |
| Microsoft (Foundry) | Yes | Provider marks | Opt-in per deployment for 24 Azure OpenAI models and 3 MAI models | Free-form text on request for verified expert organisations |
| Cohere | Yes | Provider mark | Only in EU-hosted Model Vaults; shared API not marked | On request to support |
| Amazon (Bedrock) | Yes | Anthropic's mark; OpenAI's mark | 18 Claude models on by default; 13 OpenAI GPT models only with `x-openai-watermark: true`; Nova text not stated | Through Anthropic or OpenAI programmes |
| Mistral AI | Yes, since 2026-12-02 | Statistical watermark for text; C2PA for files | Vibe always on; Studio/API opt-in; text under ~200 tokens too short to detect; code and transcription not marked | Detection API; public page detects text only inside a PDF |
| Meta | No product statement | TextSeal (research, arXiv 2605.12456) | Nothing shipped for Meta AI or Llama text | Not stated |
| DeepSeek | Visible label only | No hidden text mark stated | "AI generated" notice; terms bar removing labels | Not stated |
| Alibaba (Qwen) | No per FAQ | Model Studio answers "No" to implicit text identifiers | Qwen Chat not stated; paid AI DeepSign product adds text marks for customers | Not stated |
| Moonshot (Kimi) | Visible label + file metadata | No word-choice watermark stated | "AI generated" label; implicit identifiers in file metadata | Not stated |
| ByteDance (Doubao) | May add labels | Visible and file-metadata labels permitted by terms | Volcano Ark watermark covers images and video only | Not stated |
| Aleph Alpha, Apple, NVIDIA, IBM | No text statement found | Apple: images only; NVIDIA: optional TensorRT-LLM prototype | — | — |

Regulatory drivers:

- EU AI Act Article 50(2) applies from 2026-08-02; systems already on the market have until 2026-12-02. The Code of Practice asks signatories to watermark free-form text longer than 200 tokens, except very short text, and allows detection to be restricted to verified expert users because text detection may be misleading or low-confidence.
- China's labelling rules, in force since 2025-09-01, require visible and implicit labels; DeepSeek and Kimi describe visible labels and file-metadata identifiers rather than word-choice watermarks.
- Mistral's own compliance page states that California's AI Transparency Act aligns with the EU requirement.

## 3. Detector landscape

### 3.1 Keyed watermark detectors

These read the provider's statistical mark and require the key.

| Detector | Availability | What it returns |
| --- | --- | --- |
| Anthropic detection API | Private preview | Likelihood Claude was involved |
| OpenAI text detector | Approved organisations | Whether a textGrain signal is present |
| Mistral detection API | API key | Watermark and Content Credentials results |
| xAI detection API | Application | Whether a response was marked; header on API responses |
| Microsoft | On request | Provenance signals, including in uploaded documents |
| Google SynthID Detector | Public | Images, video, audio only; no text |

### 3.2 Classifier detectors

These ignore watermarks and score the writing itself.

| Detector | Languages | Vendor claims | Independent caveats |
| --- | --- | --- | --- |
| GPTZero | English + 20+, including Russian | Near-perfect multilingual accuracy | Perplexity and burstiness are style proxies; false positives on formal human text are documented |
| Copyleaks | 30, including Russian (`ru`) | Over 99% accuracy; false-positive rate 0.03–0.2% | Independent tests report occasional human-text flags; claims are vendor-run |
| Originality.ai | 31, including Russian | 5.0/5.0 Max evaluated on 30,000 texts in 30 languages | Multilingual accuracy varies by language and genre |
| Turnitin | Multiple | Document-level false positives under 1% for texts flagged at 20%+ AI; scores 1–19% are not shown at all; sentence-level error about 4% | The 1–19% band hides low-confidence results rather than solving them |
| Pangram | Multilingual | Over 99% accuracy; about 1 false positive in 10,000 on its own benchmark (0.0041%) | Benchmarks are self-selected; independent critics dispute the practical interpretation |
| ZeroGPT | Several | High accuracy claimed | A 2025 study measured about 64% accuracy and a 16.7% false-positive rate |
| RuATD baselines | Russian | Shared-task systems (BERT-family) | 2022 data, 14 generators; stale for 2026 models |
| Fedotova 2025 | Russian | Method paper | Single-method evaluation, not a product |

### 3.3 Russian-language detection

- Russian is supported by GPTZero, Copyleaks, and Originality.ai, and by Russian services such as Text.ru's AI detector, Antiplagiat's AI check, and Retext.AI.
- Academic Russian data is thin: RuATD 2022 is the main shared task; later work is method papers rather than a maintained benchmark.
- The RAID benchmark, the largest adversarial detector benchmark, does not include Russian. Its non-English domains are Czech and German news plus Python code.
- No published study measures how Claude, GPT, or Gemini statistical marks behave in Russian specifically. OpenAI's per-language chart covers 24 EU languages and adjusts watermark strength for weak languages; Russian is not in that chart.

### 3.4 Reliability

- Detector output is a probability, not provenance. Vendors themselves state that the absence of a mark does not prove human authorship.
- RAID (over 10 million documents, 11 LLMs, 11 genres, 12 attacks) shows classifier detectors degrade sharply under paraphrase and other semantic-preserving attacks.
- Peer-reviewed reviews in 2025–2026 report both improved false-positive rates and persistent disagreement between tools; results do not transfer across languages, genres, or model generations.

### 3.5 Commercial bypass tools and open-source detectors

- Commercial "humanizers" (Undetectable.ai, StealthGPT, HIX, Phrasly, QuillBot's paraphraser) are LLM paraphrasers with optional typo or Unicode substitution. Public comparisons show they beat some detectors on some samples and fail on others; the RAID and TSAPA results apply because the mechanism is the same paraphrase attack.
- Unicode-substitution humanizers are the weakest branch: enterprise scanners strip zero-width characters, and the substitution is visible in a character dump.
- Open-source research detectors: DetectGPT (2023), Fast-DetectGPT (2023), Binoculars (2024), RuATD BERT baselines. OpenAI's own 2023 AI-text classifier was withdrawn after low accuracy and is not a working tool today.
- No open-source tool can read a provider watermark without that provider's key; the open-source SynthID-Text implementation lets researchers study the method, not verify deployed Claude, ChatGPT, or Gemini output.

## 4. Removal and evasion: what is actually measured

| Technique | Targets | Measured effect | Source | Limits |
| --- | --- | --- | --- | --- |
| Code-point normalisation / filtering | Character layer only | Removes the carrier by construction | UTS #39; Hellmeier 2025 (ten Unicode methods) | Does nothing to statistical marks |
| Paraphrase (human or model) | Statistical marks and classifiers | OpenAI: at 1% FPR, 400-token passages drop from about 92% detection to 66% when 10% of words are replaced by synonyms, and to 17% at 25% replacement | OpenAI EU provenance page | Needs meaning-preserving rewriting; heavy paraphrase changes voice |
| Evolutionary paraphrase | Statistical marks | TSAPA (ACL Findings 2026) removes watermark signals in a black-box setting while preserving semantics | ACL 2026 findings | Requires an optimiser and many model calls; not a text-editor operation |
| Adversarial paraphrase suite | Three leading schemes | Vaporizer (arXiv 2605.07481, 2026) breaks current schemes with semantic-preserving attacks | arXiv 2605.07481 | Attack code, not prose editing |
| Character perturbation | Statistical marks | Character-level perturbations outperform token- or sentence-level ones for removal (2025) | Character-Level Perturbations paper | Degrades text; RAID-trained classifiers handle some classes |
| Translation / back-translation | Statistical marks and classifiers | Mistral: translating dilutes the text watermark; Anthropic: Claude translations themselves carry the mark | Mistral docs; Anthropic page | Changes language; outside a Russian editor's scope |
| Copy-paste, print, screenshot | Nothing | Mistral: copy-paste keeps the watermark; OpenAI: copy-paste adds no hidden material | Mistral docs; OpenAI help | Copy-paste is not removal |
| Truncation / short text | Statistical marks | Detection is unreliable under ~200 tokens; OpenAI reports ~80% at 200 tokens vs ~95% at 400 tokens | Code of Practice; OpenAI page | Shortening damages the text |
| Sampling settings (temperature, top-p) | None post-hoc | Reduce watermark strength at generation time only | Mistral docs; Anthropic page | An editor cannot change sampling |
| Zero-width insertion | Classifiers | Widely marketed as a bypass; enterprise scanners strip zero-width characters, and insertion can itself look like manipulation | Vendor tests; RAID attack set | Not reliable, and it corrupts text |
| Watermark stealing / spoofing | Statistical marks | With recovered hyperparameters, removal or spoofing becomes feasible | ETH SRI, 2026; watermark-stealing.org | Requires query access and research tooling |
| Thinking-trace drafting | Statistical marks | If the visible answer is copied from an unmarked draft, detection falls to chance (TPR = FPR) | ETH SRI, 2026 | Applies at generation time, not to finished text |

What cannot be removed or verified:

- A statistical watermark on long prose is not removable by light editing, and removal cannot be confirmed without the provider's key. Nemecek et al. (arXiv 2609.09604, 2026) show that on the open-source reimplementation the watermark's effect on prose does not exceed changing the sampling seed, while deployed systems cannot be tested publicly at all.
- C2PA and file metadata are signed. A text editor does not touch them and should not claim to.
- Visible labels required by EU or Chinese law are legal statements, not editing artefacts. Removing them may violate Article 50 and provider terms.

## 5. Bypassing vendor verification tools

"Bypass" here means defeating the provider's own verification, not a third-party classifier. Evidence is uneven: some vendors publish their own degradation curves, some schemes have been attacked in research, and several tools have no public measurements at all.

| Vendor verifier | What it checks | Who can run it | Documented ways to defeat it | What is unknown |
| --- | --- | --- | --- | --- |
| Anthropic detection API | Token watermark | Eligible organisations (regulators, media, researchers, schools) | Anthropic states that light editing probably will not remove it and that a complete rewrite replacing every word will; translated Claude output carries the mark | No public measurement; key and strength unpublished |
| OpenAI text detector | textGrain | Approved researchers and expert organisations | OpenAI's own figures: 10% synonym replacement cuts detection from ~92% to 66%, 25% to 17% at 1% FPR; third parties claim replacement above ~45% collapses it | No public checker; the technical report does not give a full attack study |
| Google SynthID (Gemini app and API) | Statistical token watermark | No public text checker; SynthID portal covers media only | ETH recovered the shared key structure, four-token context, and thinking-trace marking; watermark stealing enables removal or spoofing; code is near chance; a copied unmarked draft defeats a marked final answer | Whether stealing works against the production key at scale without insider parameters |
| Mistral verify and detection API | Statistical text watermark and C2PA files | Public page for files; API for plain text | Vendor: heavy editing, paraphrasing, or translating dilutes the mark; copy-paste, print, and screenshots do not remove it; one AI-generated portion can flag the whole document | No independent study of the text detector |
| xAI detection API | SynthID Text mark | By application | No public study | Everything beyond the opt-in switch and `x-watermark` header |
| Microsoft provenance checker | C2PA and provider marks in documents | On request | Microsoft's own docs: screenshots, conversions, and re-saves can drop Content Credentials; the text mark is per-deployment | Free-form text behaviour; no public attack data |
| Cohere, Amazon | Provider marks | Via provider programmes | No public data | Not measurable |
| C2PA verifiers (OpenAI verify, contentcredentials.org, Mistral verify) | Signed file metadata | Anyone with the file | Strip metadata, re-export, or screenshot; the credential cannot be forged, but its absence yields no signal | Whether a re-saved document keeps any second signal |
| Turnitin | Classifier AI score | Institutions | Paraphrase and rewriting reduce the score; vendor hides 1–19% scores; detection covers only nine languages: English, Spanish, Japanese, Arabic, German, Turkish, Dutch, French, Greek | Russian is not AI-scored at all; only similarity and plagiarism checking cover it |
| Pangram | Classifier | Anyone | An independent adversarial test (588 texts) reportedly made Pangram label AI text as human 86% of the time; Pangram calls itself robust to humanizers | Test details are paywalled and not replicated |
| Copyleaks, GPTZero, Originality | Classifier | Anyone | Vendor and marketing pages describe paraphrase and "humanizer" bypasses; no controlled independent per-tool study for Russian | Whether reported bypass rates survive detector updates |

Two findings matter more than any single bypass:

- Validity research (arXiv 2611.41706, 2026-11-30) shows textGrain and SynthID do not reliably hold their advertised false-positive rate for the fixed key actually deployed; conformal thresholds depend on exchangeability that breaks under distribution shift. A verifier's output is therefore unreliable in both directions, not simply beatable.
- No provider exposes a public plain-text checker, so for Anthropic, OpenAI, Google text, xAI, and Cohere the only honest statement is that bypass cannot be measured from outside. What the vendor publishes about its own degradation is the best available evidence.

## 6. Implications for this skill

- §28–§30 remove the character layer. That layer is real but is not what Anthropic, Google, OpenAI, or Mistral deploy for text; it appears through artefacts, copy-paste, and third-party tools.
- §31 can dilute statistical marks by rewriting within the source-only invariant. Measured expectations: light synonym-level edits lower detection, not eliminate it; a complete word-for-word replacement would, but that violates the skill's meaning and voice rules.
- The skill must not inject invisible characters, homoglyphs, or deliberate typos to fool classifiers. Enforcement scanners strip them, RAID-trained models treat them as attacks, and the text becomes worse. This is a rail, not a trick.
- Classifier detectors are the layer the pattern catalogue actually addresses. Results still vary by detector, language, and text length, and no verdict is guaranteed.
- Claims must stay at "weaken and clean", never "remove every mark" or "pass every detector".

## 7. Coverage and gaps

Covered here: 17 providers and 61 model rows; five mechanism classes; keyed watermark detection for six providers; nine vendor verification tools and C2PA verifiers with per-tool bypass evidence; seven commercial classifier detectors plus two research detector lines; twelve RAID attack classes; the main 2025–2026 papers on removal, robustness, and unverifiability.

Known gaps, stated rather than papered over:

- No public plain-text checker exists for any provider, so deployed marks cannot be measured from outside.
- Russian is missing from RAID, RuATD is from 2022, and no published study covers Russian statistical-mark detection for 2026 models.
- OpenAI's textGrain technical report details (sampling scheme, exact robustness curves) were not fully machine-readable in this pass; only the published summary and page figures are used.
- xAI's documentation and press reports disagree on whether Grok API text watermarking is default-on; both readings are recorded.
- Deployment hyperparameters (keys, watermark strength) are unpublished for Anthropic, OpenAI, and Mistral; ETH recovered them for Gemini only.
- Publishing-platform policies (book stores, blogging platforms, hiring systems) and their own AI-content rules were not surveyed; this document covers detection mechanisms, not platform contracts.

## Sources

- [EU Code of Practice on Transparency of AI-generated Content](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content)
- [EU AI Act Article 50](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50)
- [Anthropic: How Claude's text watermarking works](https://www.anthropic.com/news/claude-text-watermark)
- [Anthropic support: How Claude marks AI-generated content](https://support.claude.com/en/articles/16266773-how-claude-marks-ai-generated-content)
- [OpenAI: Our approach to EU text provenance rules](https://openai.com/index/eu-text-provenance/)
- [OpenAI help: Provenance signals in content processed by OpenAI tools](https://help.openai.com/en/articles/8912793-provenance-signals-in-content-processed-by-openai-tools)
- [OpenAI textGrain technical report](https://cdn.openai.com/pdf/e9508624-d767-41b6-a26d-e34ca798ada6/textgrain-entropy-calibrated-watermarking-for-language-model-text.pdf)
- [Google: SynthID Detector expansion](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/synth-id-ai-content/)
- [Google DeepMind: SynthID](https://deepmind.google/models/synthid/)
- [Mistral: Output marking and detection](https://docs.mistral.ai/resources/ai-act-output-marking)
- [xAI: Watermarking docs](https://docs.x.ai/developers/advanced-api-usage/watermarking)
- [Microsoft Learn: Provenance disclosure](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/content-safety/provenance-disclosure)
- [Cohere: Text watermarking in Model Vaults](https://docs.cohere.com/docs/model-vault/text-watermarking)
- [AWS Bedrock: Watermarking](https://docs.aws.amazon.com/bedrock/latest/userguide/watermarking.html)
- [HumanizerNerd: Which AI models watermark text (tracker, 2026-12-07)](https://humanizernerd.com/guides/which-ai-models-watermark-text/)
- [China: Measures for labeling AI-generated synthetic content](https://www.chinalawtranslate.com/en/ai-labeling/)
- [ETH SRI Lab: Probing the SynthID-text deployment on Gemini APIs](https://www.sri.inf.ethz.ch/blog/probing-synthid-gemini-apis)
- [Nemecek et al.: Watermarks Without Verification (arXiv 2609.09604)](https://arxiv.org/abs/2609.09604)
- [Ng et al.: Vaporizer, breaking LLM watermarking schemes (arXiv 2605.07481)](https://arxiv.org/abs/2605.07481)
- [Zhao et al.: TSAPA, adaptive evolutionary paraphrase attack (ACL Findings 2026)](https://aclanthology.org/2026.findings-acl.459/)
- [RAID benchmark](https://raid-bench.xyz/) and [repository](https://github.com/liamdugan/raid)
- [RuATD 2022 shared task](https://arxiv.org/abs/2206.01583)
- [Fedotova, 2025: identifying Russian LLM-generated texts](https://journals.rcsi.science/2713-3192/article/view/350763)
- [Kirchenbauer et al., 2023: A Watermark for Large Language Models](https://arxiv.org/abs/2301.10226)
- [SynthID-Text, Nature 2024](https://www.nature.com/articles/s41586-024-08025-4)
- [TextSeal, Meta research (arXiv 2605.12456)](https://arxiv.org/abs/2605.12456)
- [UTS #39: Unicode Security Mechanisms](https://www.unicode.org/reports/tr39/)
- [GPTZero supported languages](https://support.gptzero.me/articles/1682612063-what-languages-does-gptzero-support)
- [Copyleaks AI detection languages](https://docs.copyleaks.com/reference/actions/miscellaneous/ai-detection-supported-languages/)
- [Originality.ai supported languages](https://help.originality.ai/en/article/multiple-languages-how-to-use-multi-language-ai-detection-13e5plo/)
- [Pangram 4 technical overview](https://www.pangram.com/blog/pangram-4-technical)
- [Pangram third-party evaluations](https://www.pangram.com/blog/third-party-pangram-evals)
- [Turnitin AI writing detection model guide](https://guides.turnitin.com/hc/en-us/articles/28294949544717-AI-writing-detection-model)
- [Springer 2026: reliability of AI detection tools in academic context](https://link.springer.com/article/10.1007/s40979-026-00226-w)
- [DetectGPT (arXiv 2301.11305)](https://arxiv.org/abs/2301.11305)
- [Fast-DetectGPT (arXiv 2310.19142)](https://arxiv.org/abs/2310.19142)
- [Binoculars (arXiv 2401.12070)](https://arxiv.org/abs/2401.12070)
- [OpenAI: AI text classifier (2023, withdrawn)](https://openai.com/index/new-ai-classifier-for-indicating-ai-written-text/)
- [Mistral: Content authenticity and detection tools](https://mistral.ai/news/content-authenticity/)
- [Turnitin: AI writing detection expands to French and Greek](https://www.turnitin.com/press/turnitin-expands-ai-writing-detection-to-french-and-greek)
- [Dao et al.: Are AI Watermarks Valid? (arXiv 2611.41706)](https://arxiv.org/abs/2611.41706)
- [Indicator: adversarial test on an AI text detector](https://indicator.media/p/what-i-learned-running-an-adversarial-test-on-an-ai-text-detector)
