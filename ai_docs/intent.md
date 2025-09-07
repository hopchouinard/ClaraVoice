Develop ClaraVoice, a command-line pipeline that transforms selected ClaraForge Markdown into podcast-style episodes with multi-voice dialogue and on-brand sass. The app’s job is to: (1) ingest human-readable training/principle docs, (2) distill facts and outline, (3) commission a single online scriptwriting pass (e.g., GPT-5 full) to produce a lively, multi-speaker script, (4) validate the script against strict rules, (5) convert it to narration markup with speaker/emotion tags, (6) synthesize local audio with stable voices, and (7) publish artifacts back to the broader ClaraForge ecosystem. This replaces per-minute audio services with a predictable “one online call per episode” cost while keeping all audio generation local.

⸻

High-level objectives

 1. End-to-end automation: From source Markdown → episode audio + manifest in one CLI flow.
 2. Brand fidelity: Maintain distinct personas (Host, Clara, Analyst, optional Skeptic) with sass and wit as first-class constraints.
 3. Predictable cost: Exactly one scriptwriting API call per episode, cached by content hash; all TTS is local (zero per-minute fees).
 4. Reproducibility: Deterministic transforms, versioned prompts, locked schemas, and auditable manifests.
 5. Separation of concerns: Do not alter the human-facing Markdown. The pipeline produces a separate narration script optimized for TTS and keeps it isolated from source content.
 6. Operator ergonomics: Clear CLI verbs, dry runs, diffs, linting, and error messaging designed for non-expert operators.

⸻

Roles, tone, and narrative constraints (why they matter)
 • Host — energetic facilitator; opens, bridges segments, lands takeaways.
 • Clara — witty, sassy, playful; 1 pointed quip roughly every 60–90 seconds; never cruel.
 • Analyst — calm, precise, evidence-first; supplies concrete examples.
 • Skeptic (optional) — probing, respectful; one steel-man challenge per core claim.

These roles are enforced through a style lexicon (energetic, playful, calm, probing, neutral) and a JSON schema. The CLI must keep speakers distinct and ensure the “Clara voice” (sass) is present or the run fails validation.

⸻

Primary user journeys

 1. One-shot build: Operator points at a single Markdown file; ClaraVoice produces a 12–15-minute episode (script + audio + manifest).
 2. Batch build: Operator targets a folder or a list; pipeline builds only changed episodes since last run (hash-based caching).
 3. CI publish: A scheduled or event-driven run builds episodes and opens a PR (or uploads to a media bucket), appending a manifest the site can read.

⸻

CLI surface (verbs are intent; not tied to implementation)
 • ClaVoice init — create a starter config and persona/style defaults.
 • ClaVoice derive — extract fact pack from one Markdown into structured JSON (claims, terms, examples, must-not-change).
 • ClaVoice outline — produce a 3-act beat sheet (hook/core/takeaways) that binds beats to speakers and facts.
 • ClaVoice script — single online call to generate a full multi-voice script JSON (speaker, style, text blocks). Uses cached results if inputs unchanged.
 • ClaVoice lint — validate script JSON: schema, persona consistency, sass quota, coverage of claims, word/turn limits.
 • ClaVoice narr — convert script JSON into narration markup (engine-agnostic, with speaker/style/pacing tags).
 • ClaVoice render — synthesize audio locally per block with stable voices; normalize, assemble, and export final MP3/WAV + cue sheet.
 • ClaVoice build — run the full chain (derive → outline → script → lint → narr → render) with caching and resumable steps.
 • ClaVoice diff — compare scripts between commits; show what changed at the block/beat level.
 • ClaVoice cache — show or purge cached artifacts keyed by content hash + preset.
 • ClaVoice publish — deliver outputs (audio + manifest) to a target (PR to repo or upload to storage).
 • ClaVoice doctor — environment diagnostics (TTS engines available, voice refs found, API quotas, audio utils present).

Each verb supports --src, --out, --preset, --changed-only, --dry-run, --json, --verbose, and --fail-on-warn (where relevant).

⸻

Inputs and artifacts (what goes in/out and why)

Inputs (operator provides):
 • A source Markdown file (ClaraForge doc). It remains unmodified.
 • Optional episode preset (e.g., “default”, “beginner-friendly”, “expert-paced”) that adjusts target duration, quip density, and pacing.
 • Persona reference voices (30–60s clean samples) for engines that support cloning (to maintain voice identity across episodes).

Derived artifacts (pipeline generates):

 1. Fact pack JSON — distilled claims/terms/examples/must-not-change; used to constrain scriptwriting and enable coverage checks.
 2. Outline JSON — 3-act beats with who (speakers) and facts per beat; ensures the dialogue structure mirrors teaching goals.
 3. Script JSON — the full podcast dialogue, strictly structured; this is the sole output from the online model and is cached forever.
 4. Narration markup — engine-agnostic blocks (speaker, style, pause, text) to drive any TTS adapter consistently.
 5. Audio files — per-block WAVs (for assembly) and the final episode MP3/WAV; normalized to spoken-word standards (e.g., −16 LUFS).
 6. Manifest JSON — episode metadata (title, duration target, speakers used, content hash, model/version, prompt IDs, cost estimate, timestamps) for auditability and site integration.

⸻

Processing stages (what each stage does and why)

1) derive: Distill source → fact pack
 • Goal: Extract the “non-negotiable” truths and teaching examples from the source. Reduce hallucination risk later.
 • Behavior: Identify core claims (1 sentence each), key terms (short defs), pairs of bad vs good examples (when present), and verbatim “must-not-change” statements.
 • Constraints: Be conservative; avoid inference. If the source is ambiguous, include fewer claims and expand later in script with rhetorical clarifications.
 • Outputs: *.fact.json (includes a minimal summary and list of claims/terms/examples/must-not-change).

2) outline: Plan beats and speaker assignments
 • Goal: Transform the fact pack into a 3-act beat sheet that prescribes who talks where and which facts each beat must cover.
 • Behavior: Allocate speaking turns to avoid monotony, place examples in Act II, and reserve synthesis/CTA for Act III.
 • Constraints: Zero new facts; facts[] must be drawn from the fact pack’s claims[]. Each core claim should appear in at least one beat.
 • Outputs: *.outline.json with acts = [hook, core, takeaways], each containing beats {goal, who, facts, notes}.

3) script: Commission a single online script
 • Goal: Produce the entire multi-voice script with humor and persona richness in one API call, then cache.
 • Behavior: Use the fact pack + outline as hard constraints; obey persona bibles; keep turns short (2–4 sentences) and ≤60 words.
 • Constraints: No new claims. Must include a cold open and a callback in Act III. Enforce styles from the lexicon (energetic, playful, calm, probing, neutral).
 • Outputs: *.script.json with meta{title,duration_target} and blocks[{speaker,style,text}].
 • Caching: Keyed by (source_content_hash, preset_id, persona_version, prompt_version, model_id). If unchanged, skip API call and reuse.

4) lint: Validate the script rigorously
 • Schema validation: All blocks conform to enum sets; lengths within bounds.
 • Coverage: Every claim from the fact pack appears at least once; report missing claims.
 • Persona checks: Clara’s proportion of playful blocks meets minimum sass threshold; Analyst remains mostly calm; Host primarily energetic.
 • Pacing: Total word count within target band (e.g., 1.6–1.9k words); no block >60 words; optional split recommendations.
 • Safety/style: Reject demeaning humor; ensure “must-not-change” statements remain semantically intact.
 • Outcome: Hard fail on schema/coverage; soft warnings on pacing/tone (configurable --fail-on-warn).

5) narr: Convert to narration markup
 • Goal: Produce an engine-agnostic script with explicit speaker, style, and pacing hints (pause_ms, optional tempo).
 • Behavior: Add default pauses between turns; expose per-role overrides (e.g., quicker Host, slightly longer Analyst pauses).
 • Output: *.narr.md (or .narr.txt) composed of fenced blocks that downstream TTS adapters read deterministically.

6) render: Synthesize and assemble audio locally
 • Goal: Generate stable, consistent voices with zero per-minute cost.
 • Behavior: Route each block to its assigned TTS engine (e.g., cloned Clara via a cloning engine; Analyst via a narrating engine). Respect style mappings from the lexicon (e.g., playful → emotion:friendly).
 • Assembly: Stitch per-block WAVs, insert configured silences, apply fades where needed, and loudness-normalize to −16 LUFS; export MP3/WAV and optional cue sheet.
 • Outputs: episode.mp3 (or .wav) and a *.render.json containing timings for seeking or captioning later.

7) publish: Deliver artifacts
 • Goal: Make outputs accessible without polluting source repos.
 • Behavior: Option A: open a PR to a designated path (e.g., site/static/audio/…) with audio + manifest; Option B: push to a storage bucket and emit URLs.
 • Manifest: Always write/update a machine-readable manifest with episode metadata, SHA hashes, model IDs, prompt versions, and cost estimates.

⸻

Configuration & presets (why operators need this)
 • Personas & voices: Map host|clara|analyst|skeptic to engines and reference audio. Keep identity stable across episodes.
 • Style lexicon: Central mapping from abstract styles to engine parameters (e.g., playful → {emotion:"friendly", pitch:+0.3}).
 • Durations & pacing: Presets (e.g., 10, 15, 20 minutes) to adjust target word counts and pauses.
 • Sass policy: Minimum proportion of Clara blocks marked playful; configurable quip density.
 • Cost guardrails: Per-run token ceilings with abort/confirm behavior; on-screen estimates before making the API call.
 • Censor/brand rules: Disallowed phrases; safe-humor constraints; enforce non-demeaning tone.

⸻

Reliability & ops requirements
 • Idempotence: Re-running with unchanged inputs must skip online calls and reproduce identical outputs.
 • Hashing: Compute a content hash from source Markdown + preset + persona/style versions to drive caching and manifest IDs.
 • Retry & backoff: For online calls; deterministic seed for repeatability where the provider allows.
 • Observability: Verbose logs with step durations, token counts, estimated and actual cost, and any warnings.
 • Dry-run: --dry-run prints planned actions, token estimates, and validation expectations without side effects.
 • Diffing: ClaVoice diff highlights changes in claims, beats, or dialogue to support editorial review.

⸻

Validation & quality gates (what success looks like)
 • Schema-clean JSON (script) on every run; no ad-hoc prose.
 • Claims coverage = 100% unless a claim is explicitly excluded in a preset.
 • Persona separation obvious without labels: readers should identify speakers by tone alone.
 • Sass bar met: Clara’s lines consistently witty/playful without meanness.
 • Audio quality: No clipping; loudness at −16 LUFS; pauses natural; crossfades smooth.

⸻

Error classes & operator guidance
 • SchemaError: Script JSON invalid; run ClaVoice lint --fix to auto-split long turns or re-request a repair pass.
 • CoverageError: Missing claims; the CLI offers a targeted patch (small supplementary API call) restricted to specific beats.
 • PersonaDriftWarning: Style proportions off; operator can accept or request auto-rebalancing (local edit) before render.
 • EngineUnavailable: Local TTS adapter missing; ClaVoice doctor prints remediation steps.
 • QuotaExceeded: Online API budget exceeded; CLI aborts before call and suggests --force or scheduling.

⸻

Security & data handling
 • Privacy: Only the scriptwriting stage uses the online provider; all audio is local.
 • Minimize leakage: Send fact pack + outline + tiny style guide, not the raw repo history; redact secrets if present.
 • Cache hygiene: Store online outputs with hashed keys; provide ClaVoice cache purge --older-than to limit retention.

⸻

Success metrics (why this matters)
 • Time-to-episode: Single command from clean Markdown to publishable audio.
 • Cost per episode: Pennies (tokens only once; zero for audio).
 • Brand fidelity: Human spot checks show Clara’s sass and role separation without manual rewrites.
 • Reusability: Same pipeline works across all future ClaraForge trainings—drop a new doc, get a new episode.

⸻

Example end-to-end operator flow (behavioral spec)

 1. Operator runs
ClaVoice build --src cf/trainings/context_is_king.md --preset default --verbose
 2. CLI prints a plan with token estimate and cost ceiling; operator confirms.
 3. derive and outline complete locally; script makes one API call; output cached.
 4. lint passes claim coverage and persona rules; a pacing warning auto-splits two long turns.
 5. narr produces tagged narration blocks with pauses tuned per role.
 6. render synthesizes voices locally; LUFS normalization applied; MP3 exported.
 7. publish opens a PR adding context_is_king.mp3 and updates episodes.manifest.json.
 8. Manifest records the source hash, model ID, prompt version, total tokens/cost, and TTS engine versions.

⸻
X
Bottom line: ClaraVoice is a purpose-built CLI that lets you feed ClaraForge documents in one side and get on-brand, multi-voice, sassy podcast episodes out the other—with exactly one low-cost online step, full reproducibility, and zero per-minute audio fees.

---
X
We are going to generate this using Python with Typer for the CLI, Pydantic/jsonschema for structured artifacts, and blake3 for content-hash caching. The single online scriptwriting call will use the OpenAI SDK via POML while all TTS and audio rendering run locally with OpenVoice / XTTS‑v2 plus ffmpeg/pydub (−16 LUFS normalization). Outputs (script, narration markup, audio, manifest) are machine-readable JSON and can be published via a GitHub PR or uploaded to object storage; CI uses GitHub Actions with pytest and structlog for observability.

---
X
I want you to go through the implementation plan and implementation details, looking for areas that could
benefit from additional research. For those areas that you identify that require further research, I want you to update the research document with additional details about the specific versions that we are going to be using in this ClaraVoice application and spawn parallel research tasks to clarify
any details using research from the web.

---
X
Now I want you to go and audit the implementation plan and the implementation detail files.
Read through it with an eye on determining whether or not there is a sequence of tasks that you need to be doing that are obvious from reading this. Because I don't know if there's enough here. For example, when I look at the core implementation, it would be useful to reference the appropriate places in the implementation
details where it can find the information as it walks through each step in the core implementation or in the refinement.

---
X
Cross-check the details to see if there are any over-engineered pieces. If over-engineered components or decisions exist, please resolve them. Ensure that your code follows the 'constitution.md' as the foundational piece that you must adhere to when establishing the plan.

---
X
/tasks Break down the specification and technical plan for this project into a detailed, actionable list of tasks. Each task should be clear, independently executable, and include enough detail for an agent to implement in sequence. Prioritize foundational tasks first, then layer in features according to dependencies.

---
