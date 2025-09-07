# Implementation Plan: ClaraVoice Podcast Pipeline

**Branch**: `002-develop-claravoice-a` | **Date**: 2025-09-07 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-develop-claravoice-a/spec.md`

## Execution Flow (/plan command scope)
```
1. Load feature spec from Input path
   → If not found: ERROR "No feature spec at {path}"
2. Fill Technical Context (scan for NEEDS CLARIFICATION)
   → Detect Project Type from context (web=frontend+backend, mobile=app+api)
   → Set Structure Decision based on project type
3. Evaluate Constitution Check section below
   → If violations exist: Document in Complexity Tracking
   → If no justification possible: ERROR "Simplify approach first"
   → Update Progress Tracking: Initial Constitution Check
4. Execute Phase 0 → research.md
   → If NEEDS CLARIFICATION remain: ERROR "Resolve unknowns"
5. Execute Phase 1 → contracts, data-model.md, quickstart.md, agent-specific template file (e.g., `CLAUDE.md` for Claude Code, `.github/copilot-instructions.md` for GitHub Copilot, or `GEMINI.md` for Gemini CLI).
6. Re-evaluate Constitution Check section
   → If new violations: Refactor design, return to Phase 1
   → Update Progress Tracking: Post-Design Constitution Check
7. Plan Phase 2 → Describe task generation approach (DO NOT create tasks.md)
8. STOP - Ready for /tasks command
```

**IMPORTANT**: The /plan command STOPS at step 7. Phases 2-4 are executed by other commands:
- Phase 2: /tasks command creates tasks.md
- Phase 3-4: Implementation execution (manual or via tools)

## Summary
ClaraVoice transforms ClaraForge Markdown training documents into podcast episodes with multi-voice dialogue and on-brand sass through an automated CLI pipeline. The system extracts facts, generates scripts via single API calls (cached), validates persona consistency, synthesizes audio locally, and publishes artifacts—replacing per-minute audio costs with predictable token-based pricing.

## Technical Context
**Language/Version**: Python 3.11+  
**Primary Dependencies**: Typer (CLI), Pydantic/jsonschema (structured data), OpenAI SDK via POML (script generation), OpenVoice/XTTS-v2 (local TTS), ffmpeg/pydub (audio processing)  
**Storage**: File-based with blake3 content-hash caching, JSON artifacts, optional object storage/GitHub integration  
**Testing**: pytest with structlog for observability  
**Target Platform**: Cross-platform CLI (Linux, macOS, Windows)
**Project Type**: single - CLI application with library components  
**Performance Goals**: Single 12-15 minute episode in <5 minutes total, 1 API call per episode (cached)  
**Constraints**: -16 LUFS audio normalization, deterministic builds, local TTS (zero per-minute costs), 100% claims coverage  
**Scale/Scope**: Batch processing dozens of training documents, CI/CD integration, multi-voice synthesis

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Simplicity**:
- Projects: 1 (single CLI project with libraries)
- Using framework directly? ✅ (Typer CLI, Pydantic models, direct OpenAI/TTS calls)
- Single data model? ✅ (Unified Episode/Script/FactPack entities, no DTOs)
- Avoiding patterns? ✅ (Direct file I/O, no Repository pattern for simple file operations)

**Architecture**:
- EVERY feature as library? ✅ (derive, outline, script, lint, narr, render, cache, publish as libraries)
- Libraries listed: clara_voice_derive (fact extraction), clara_voice_script (API generation), clara_voice_validate (schema/persona validation), clara_voice_audio (TTS/rendering), clara_voice_cache (blake3 hashing), clara_voice_publish (GitHub/storage integration)
- CLI per library: ✅ (each command via Typer with --help/--version/--json/--dry-run)
- Library docs: ✅ (llms.txt format planned with API contracts and examples)

**Testing (NON-NEGOTIABLE)**:
- RED-GREEN-Refactor cycle enforced? ✅ (Tests written first, must fail, then implement)
- Git commits show tests before implementation? ✅ (Will commit failing tests, then implementation)
- Order: Contract→Integration→E2E→Unit strictly followed? ✅ (Contract tests for JSON schemas, integration for TTS/API, E2E for full pipeline)
- Real dependencies used? ✅ (Actual OpenAI API calls in tests, real TTS engines, real file system)
- Integration tests for: ✅ (Library contracts, schema changes, API integration, audio pipeline)
- FORBIDDEN: Implementation before test, skipping RED phase ✅

**Observability**:
- Structured logging included? ✅ (structlog with JSON output, step durations, token counts)
- Frontend logs → backend? N/A (CLI application)
- Error context sufficient? ✅ (Schema validation errors, API failures, TTS engine diagnostics)

**Versioning**:
- Version number assigned? ✅ (0.1.0 - semantic versioning)
- BUILD increments on every change? ✅ (Will increment on each feature/fix)
- Breaking changes handled? ✅ (Schema version compatibility, migration for cache format changes)

## Project Structure

### Documentation (this feature)
```
specs/[###-feature]/
├── plan.md              # This file (/plan command output)
├── research.md          # Phase 0 output (/plan command)
├── data-model.md        # Phase 1 output (/plan command)
├── quickstart.md        # Phase 1 output (/plan command)
├── contracts/           # Phase 1 output (/plan command)
└── tasks.md             # Phase 2 output (/tasks command - NOT created by /plan)
```

### Source Code (repository root)
```
# Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure]
```

**Structure Decision**: Option 1 (Single project) - CLI application with library components, no web/mobile interfaces

## Phase 0: Outline & Research
1. **Extract unknowns from Technical Context** above:
   - For each NEEDS CLARIFICATION → research task
   - For each dependency → best practices task
   - For each integration → patterns task

2. **Generate and dispatch research agents**:
   ```
   For each unknown in Technical Context:
     Task: "Research {unknown} for {feature context}"
   For each technology choice:
     Task: "Find best practices for {tech} in {domain}"
   ```

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

## Phase 1: Design & Contracts
*Prerequisites: research.md complete*

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships
   - Validation rules from requirements
   - State transitions if applicable

2. **Generate API contracts** from functional requirements:
   - For each user action → endpoint
   - Use standard REST/GraphQL patterns
   - Output OpenAPI/GraphQL schema to `/contracts/`

3. **Generate contract tests** from contracts:
   - One test file per endpoint
   - Assert request/response schemas
   - Tests must fail (no implementation yet)

4. **Extract test scenarios** from user stories:
   - Each story → integration test scenario
   - Quickstart test = story validation steps

5. **Update agent file incrementally** (O(1) operation):
   - Run `/scripts/update-agent-context.sh [claude|gemini|copilot]` for your AI assistant
   - If exists: Add only NEW tech from current plan
   - Preserve manual additions between markers
   - Update recent changes (keep last 3)
   - Keep under 150 lines for token efficiency
   - Output to repository root

**Output**: data-model.md, /contracts/*, failing tests, quickstart.md, agent-specific file

## Phase 2: Task Planning Approach
*This section describes what the /tasks command will do - DO NOT execute during /plan*

**Task Generation Strategy**:
- Load `/templates/tasks-template.md` as base
- Generate tasks from Phase 1 design docs (contracts, data model, quickstart)
- Each contract → contract test task [P]
- Each entity → model creation task [P] 
- Each user story → integration test task
- Implementation tasks to make tests pass

**Detailed Task Mapping** (for /tasks command execution):

### Core Data Models → Pydantic Implementation Tasks
Reference: `data-model.md` sections + `contracts/cli-commands.json` schemas
1. **Episode Model** → `src/models/episode.py` + schema tests
2. **Script/DialogueBlock Models** → `src/models/script.py` + validation tests  
3. **FactPack/CoreClaim Models** → `src/models/fact_pack.py` + extraction tests
4. **Outline/Act/Beat Models** → `src/models/outline.py` + structure tests
5. **Persona/VoiceConfig Models** → `src/models/persona.py` + TTS integration tests
6. **Manifest/CacheEntry Models** → `src/models/manifest.py` + serialization tests

### CLI Commands → Service Implementation Tasks
Reference: `research.md` technical specifications + `quickstart.md` usage patterns
1. **init command** → `src/services/init.py` (ref: research.md "Configuration Management")
2. **derive command** → `src/services/derive.py` (ref: research.md "Content Processing")
3. **outline command** → `src/services/outline.py` (ref: data-model.md "Outline" entity)
4. **script command** → `src/services/script.py` (ref: research.md "POML Integration") 
5. **lint command** → `src/services/validate.py` (ref: data-model.md validation rules)
6. **narr command** → `src/services/narr.py` (ref: quickstart.md narration examples)
7. **render command** → `src/services/audio.py` (ref: research.md "Audio Processing")
8. **build command** → `src/services/build.py` (orchestrates above services)
9. **diff/cache commands** → `src/services/cache.py` (ref: research.md "blake3-py Implementation")
10. **publish command** → `src/services/publish.py` (ref: research.md "GitHub Automation")
11. **doctor command** → `src/services/doctor.py` (ref: quickstart.md troubleshooting)

### Integration Libraries → Utility Implementation Tasks  
Reference: `research.md` detailed specifications
1. **Content Hashing** → `src/lib/cache.py` (ref: research.md "blake3ContentAddressableCache")
2. **Audio Processing** → `src/lib/audio.py` (ref: research.md "PodcastAudioProcessor") 
3. **TTS Integration** → `src/lib/tts.py` (ref: research.md "OpenVoice V2" implementation)
4. **Prompt Management** → `src/lib/prompts.py` (ref: research.md "PromptManager")
5. **GitHub API** → `src/lib/github.py` (ref: research.md "create_episode_pr")
6. **Validation Engine** → `src/lib/validation.py` (schema + persona + coverage validation)

### CLI Interface → Typer Command Tasks
Reference: `quickstart.md` command examples + `contracts/cli-commands.json`
1. **Main CLI App** → `src/cli/main.py` (Typer app setup)
2. **Command Routing** → `src/cli/commands/` (one file per command)
3. **Common Options** → `src/cli/options.py` (--dry-run, --verbose, --json, etc.)
4. **Error Handling** → `src/cli/exceptions.py` (custom exception hierarchy)

**Ordering Strategy**:
- **Phase A**: Models + Contract Tests (parallel execution possible)
- **Phase B**: Core Services (derive → outline → script → lint → narr → render dependency chain)
- **Phase C**: Utility Libraries (parallel with Phase B where independent)  
- **Phase D**: CLI Interface (depends on services completion)
- **Phase E**: Integration Tests (full pipeline validation)

**Cross-Reference Map**:
- All model classes → `data-model.md` entity definitions
- All service implementations → `research.md` technical specifications  
- All CLI commands → `quickstart.md` usage examples
- All JSON schemas → `contracts/cli-commands.json` validation
- All configuration → `quickstart.md` setup examples

**Estimated Output**: 35-40 numbered, ordered tasks in tasks.md with explicit references

**IMPORTANT**: This phase is executed by the /tasks command, NOT by /plan

## Phase 3+: Future Implementation
*These phases are beyond the scope of the /plan command*

**Phase 3**: Task execution (/tasks command creates tasks.md)  
**Phase 4**: Implementation (execute tasks.md following constitutional principles)  
**Phase 5**: Validation (run tests, execute quickstart.md, performance validation)

### Implementation Execution Guidance
*For use during Phase 4 implementation*

**Key Reference Documents**:
- `research.md` → Complete technical implementations with code examples
- `data-model.md` → Entity definitions, relationships, and validation rules  
- `contracts/cli-commands.json` → JSON schema contracts for all data structures
- `quickstart.md` → User-facing CLI interface patterns and examples
- `CLAUDE.md` → Development guidelines and technology stack decisions

**Implementation Dependencies**:
1. **Models First**: All Pydantic models must validate against `contracts/cli-commands.json` schemas
2. **Services Second**: Each service implementation must reference corresponding `research.md` technical specification
3. **CLI Last**: Typer commands must match `quickstart.md` usage examples exactly
4. **Tests Throughout**: Every implementation must have failing tests written first (TDD)

**Quality Gates**:
- All models pass contract validation tests
- All services pass integration tests with real dependencies (OpenAI API, TTS engines, file system)
- CLI interface matches quickstart examples exactly
- Full pipeline test: Markdown input → MP3 output in <5 minutes
- Audio quality validation: -16 LUFS, no clipping, proper persona voice routing

**Cross-Reference Validation**:
Before marking any task complete, verify:
- Implementation matches referenced specification section
- All configuration options from `quickstart.md` are supported
- Error handling matches patterns described in `research.md`
- Performance targets from technical context are met

## Complexity Tracking
*Fill ONLY if Constitution Check has violations that must be justified*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |


## Progress Tracking
*This checklist is updated during execution flow*

**Phase Status**:
- [x] Phase 0: Research complete (/plan command)
- [x] Phase 1: Design complete (/plan command)
- [x] Phase 2: Task planning complete (/plan command - describe approach only)
- [ ] Phase 3: Tasks generated (/tasks command)
- [ ] Phase 4: Implementation complete
- [ ] Phase 5: Validation passed

**Gate Status**:
- [x] Initial Constitution Check: PASS
- [x] Post-Design Constitution Check: PASS
- [x] All NEEDS CLARIFICATION resolved
- [ ] Complexity deviations documented (none required)

---
*Based on Constitution v2.1.1 - See `/memory/constitution.md`*