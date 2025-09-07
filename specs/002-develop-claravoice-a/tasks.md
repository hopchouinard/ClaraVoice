# Tasks: ClaraVoice Podcast Pipeline

**Input**: Design documents from `/specs/002-develop-claravoice-a/`
**Prerequisites**: plan.md (✓), research.md (✓), data-model.md (✓), contracts/ (✓), quickstart.md (✓)

## Execution Flow (main)
```
1. Load plan.md from feature directory
   → Tech stack: Python 3.11+, Typer, Pydantic, OpenAI SDK, OpenVoice, blake3
   → Structure: Single CLI project with library components
2. Load design documents:
   → data-model.md: 7 entities → 7 model tasks
   → contracts/: CLI command schemas → contract test tasks
   → research.md: Technical implementations → setup tasks
   → quickstart.md: User scenarios → integration test tasks
3. Generate tasks by category (42 total tasks)
4. Apply TDD rules: Tests before implementation
5. Mark [P] for parallel execution (different files)
6. Validate completeness: All entities, commands, and contracts covered
```

## Format: `[ID] [P?] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Path Conventions
- **Single project**: `src/`, `tests/` at repository root
- All paths relative to `/Users/pchouinard/Dev/ClaraVoice/`

## Phase 3.1: Setup

- [ ] T001 Create project structure with src/, tests/, and config directories
- [ ] T002 Initialize Python project with pyproject.toml, setup.py, and requirements.txt
- [ ] T003 [P] Configure linting (mypy, flake8) and formatting (black) tools
- [ ] T004 [P] Install core dependencies: typer, pydantic, openai, blake3, pygithub
- [ ] T005 [P] Install audio dependencies: ffmpeg-normalize, pydub, soundfile, pyloudnorm
- [ ] T006 [P] Setup pytest configuration with structlog integration

## Phase 3.2: Contract Tests First (TDD) ⚠️ MUST COMPLETE BEFORE 3.3
**CRITICAL: These tests MUST be written and MUST FAIL before ANY implementation**

### Data Model Contract Tests
- [ ] T007 [P] Contract test Episode schema validation in tests/contract/test_episode_contract.py
- [ ] T008 [P] Contract test Script schema validation in tests/contract/test_script_contract.py  
- [ ] T009 [P] Contract test FactPack schema validation in tests/contract/test_factpack_contract.py
- [ ] T010 [P] Contract test Outline schema validation in tests/contract/test_outline_contract.py
- [ ] T011 [P] Contract test Persona schema validation in tests/contract/test_persona_contract.py
- [ ] T012 [P] Contract test Manifest schema validation in tests/contract/test_manifest_contract.py
- [ ] T013 [P] Contract test CacheEntry schema validation in tests/contract/test_cache_contract.py

### CLI Command Integration Tests  
- [ ] T014 [P] Integration test clara-voice init command in tests/integration/test_init_command.py
- [ ] T015 [P] Integration test clara-voice derive command in tests/integration/test_derive_command.py
- [ ] T016 [P] Integration test clara-voice outline command in tests/integration/test_outline_command.py
- [ ] T017 [P] Integration test clara-voice script command in tests/integration/test_script_command.py
- [ ] T018 [P] Integration test clara-voice lint command in tests/integration/test_lint_command.py
- [ ] T019 [P] Integration test clara-voice render command in tests/integration/test_render_command.py
- [ ] T020 [P] Integration test full pipeline build command in tests/integration/test_build_pipeline.py

## Phase 3.3: Core Data Models (ONLY after tests are failing)

- [ ] T021 [P] Episode model with UUID, content_hash, and state transitions in src/models/episode.py
- [ ] T022 [P] Script and DialogueBlock models with validation rules in src/models/script.py
- [ ] T023 [P] FactPack and CoreClaim models with extraction logic in src/models/fact_pack.py  
- [ ] T024 [P] Outline, Act, and Beat models with 3-act structure in src/models/outline.py
- [ ] T025 [P] Persona and VoiceConfiguration models for TTS in src/models/persona.py
- [ ] T026 [P] Manifest and ProductionMetadata models in src/models/manifest.py
- [ ] T027 [P] CacheEntry model with blake3 hash keys in src/models/cache_entry.py

## Phase 3.4: Core Library Utilities

- [ ] T028 [P] Blake3 content hashing utilities with memory mapping in src/lib/cache.py
- [ ] T029 [P] Audio processing with -16 LUFS normalization in src/lib/audio.py
- [ ] T030 [P] OpenVoice TTS integration with voice cloning in src/lib/tts.py
- [ ] T031 [P] POML prompt management with caching in src/lib/prompts.py
- [ ] T032 [P] GitHub API integration for PR creation in src/lib/github.py
- [ ] T033 [P] Validation engine for schemas and personas in src/lib/validation.py

## Phase 3.5: CLI Command Services

- [ ] T034 init service - configuration and persona setup in src/services/init.py
- [ ] T035 derive service - fact extraction from Markdown in src/services/derive.py  
- [ ] T036 outline service - 3-act beat generation in src/services/outline.py
- [ ] T037 script service - OpenAI API integration with caching in src/services/script.py
- [ ] T038 lint service - script validation against rules in src/services/validate.py
- [ ] T039 narr service - narration markup conversion in src/services/narr.py
- [ ] T040 render service - audio synthesis and assembly in src/services/audio.py
- [ ] T041 build service - full pipeline orchestration in src/services/build.py
- [ ] T042 cache service - artifact management in src/services/cache.py
- [ ] T043 publish service - GitHub/storage deployment in src/services/publish.py  
- [ ] T044 doctor service - environment diagnostics in src/services/doctor.py

## Phase 3.6: CLI Interface

- [ ] T045 Main Typer CLI application setup in src/cli/main.py
- [ ] T046 Command routing and option handling in src/cli/commands/
- [ ] T047 Common CLI options (--dry-run, --verbose, --json) in src/cli/options.py
- [ ] T048 Custom exception hierarchy and error handling in src/cli/exceptions.py

## Phase 3.7: Integration & Polish

- [ ] T049 [P] Unit tests for validation logic in tests/unit/test_validation.py
- [ ] T050 [P] Unit tests for cache operations in tests/unit/test_cache.py
- [ ] T051 [P] Unit tests for audio processing in tests/unit/test_audio.py
- [ ] T052 Performance test - full episode <5 minutes in tests/performance/test_episode_timing.py
- [ ] T053 [P] End-to-end test with real Markdown → MP3 in tests/e2e/test_full_pipeline.py
- [ ] T054 [P] Documentation generation from quickstart examples

## Dependencies

**Sequential Dependencies**:
- T001-T006 (Setup) → All other tasks
- T007-T020 (Tests) → T021-T048 (Implementation) 
- T021-T027 (Models) → T034-T044 (Services)
- T028-T033 (Libraries) → T034-T044 (Services)
- T034-T044 (Services) → T045-T048 (CLI)
- T021-T048 (Core) → T049-T054 (Polish)

**Specific Blocking Dependencies**:
- T021 (Episode model) blocks T034, T037, T041
- T022 (Script model) blocks T037, T038, T039
- T028 (Cache utilities) blocks T037, T042
- T029 (Audio utilities) blocks T040
- T030 (TTS integration) blocks T040
- T031 (Prompt management) blocks T037

## Parallel Execution Examples

### Contract Tests (T007-T013):
```bash
# Launch all model contract tests together:
Task: "Contract test Episode schema validation in tests/contract/test_episode_contract.py"
Task: "Contract test Script schema validation in tests/contract/test_script_contract.py" 
Task: "Contract test FactPack schema validation in tests/contract/test_factpack_contract.py"
Task: "Contract test Outline schema validation in tests/contract/test_outline_contract.py"
Task: "Contract test Persona schema validation in tests/contract/test_persona_contract.py"
Task: "Contract test Manifest schema validation in tests/contract/test_manifest_contract.py"
Task: "Contract test CacheEntry schema validation in tests/contract/test_cache_contract.py"
```

### Data Models (T021-T027):
```bash  
# Launch all model implementations together:
Task: "Episode model with UUID, content_hash, and state transitions in src/models/episode.py"
Task: "Script and DialogueBlock models with validation rules in src/models/script.py"
Task: "FactPack and CoreClaim models with extraction logic in src/models/fact_pack.py"
Task: "Outline, Act, and Beat models with 3-act structure in src/models/outline.py"
Task: "Persona and VoiceConfiguration models for TTS in src/models/persona.py"
Task: "Manifest and ProductionMetadata models in src/models/manifest.py"
Task: "CacheEntry model with blake3 hash keys in src/models/cache_entry.py"
```

### Utility Libraries (T028-T033):
```bash
# Launch all library utilities together:
Task: "Blake3 content hashing utilities with memory mapping in src/lib/cache.py"
Task: "Audio processing with -16 LUFS normalization in src/lib/audio.py"
Task: "OpenVoice TTS integration with voice cloning in src/lib/tts.py"
Task: "POML prompt management with caching in src/lib/prompts.py"
Task: "GitHub API integration for PR creation in src/lib/github.py"
Task: "Validation engine for schemas and personas in src/lib/validation.py"
```

## Implementation References

**Each task should reference specific sections:**
- T021-T027: Reference `data-model.md` entity definitions
- T028-T033: Reference `research.md` technical implementations
- T034-T044: Reference `research.md` + `quickstart.md` usage patterns
- T007-T020: Reference `contracts/cli-commands.json` schemas
- T045-T048: Reference `quickstart.md` CLI examples

## Validation Checklist
*GATE: Checked before task completion*

- [x] All 7 entities have model tasks (T021-T027)
- [x] All 12 CLI commands have service tasks (T034-T044)  
- [x] All data models have contract tests (T007-T013)
- [x] All CLI commands have integration tests (T014-T020)
- [x] Tests come before implementation (Phase 3.2 → 3.3)
- [x] Parallel tasks use different files
- [x] Each task specifies exact file path
- [x] Dependencies clearly mapped

## Notes
- [P] tasks = different files, no dependencies
- Verify tests fail before implementing  
- Commit after each task completion
- Reference research.md for technical implementation details
- Use quickstart.md examples for CLI interface patterns
- Validate against contracts/cli-commands.json schemas