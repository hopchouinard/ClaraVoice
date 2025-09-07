# ClaraVoice Development Guidelines

Auto-generated from feature plans. Last updated: 2025-09-07

## Active Technologies

**Language/Version**: Python 3.11+  
**Primary Dependencies**: Typer (CLI), Pydantic/jsonschema (structured data), OpenAI SDK via POML (script generation), OpenVoice/XTTS-v2 (local TTS), ffmpeg/pydub (audio processing)  
**Storage**: File-based with blake3 content-hash caching, JSON artifacts  
**Testing**: pytest with structlog for observability  
**Project Type**: Single CLI application with library components

## Project Structure
```
src/
├── models/          # Pydantic data models (Episode, Script, FactPack, etc.)
├── services/        # Core pipeline services (derive, outline, script, render)
├── cli/            # Typer CLI commands and routing
└── lib/            # Shared utilities (caching, validation, audio processing)

tests/
├── contract/       # JSON schema contract tests
├── integration/    # API integration and TTS pipeline tests  
└── unit/          # Library unit tests
```

## CLI Commands Architecture
Each command is a library function exposed via Typer:

- `clara-voice init` - Initialize configuration and personas
- `clara-voice derive` - Extract FactPack from Markdown (local processing)
- `clara-voice outline` - Generate 3-act Outline from FactPack (local processing)
- `clara-voice script` - Generate Script via OpenAI API (cached by content hash)
- `clara-voice lint` - Validate Script against schema and persona rules
- `clara-voice narr` - Convert Script to narration markup (local processing)
- `clara-voice render` - Synthesize audio using local TTS engines (OpenVoice/XTTS-v2)
- `clara-voice build` - Execute full pipeline with caching and resumption
- `clara-voice diff` - Compare scripts between versions
- `clara-voice cache` - Manage blake3-keyed content cache
- `clara-voice publish` - Deploy to GitHub PR or object storage
- `clara-voice doctor` - Environment diagnostics

## Key Data Models (Pydantic)
- **Episode**: Complete podcast production unit with metadata
- **Script**: Multi-voice dialogue with speaker/style blocks
- **FactPack**: Distilled claims/terms/examples from source
- **Outline**: 3-act structure with speaker assignments
- **DialogueBlock**: Individual speaking turn (≤60 words, style-annotated)
- **ValidationReport**: Schema/persona/coverage validation results

## Caching Strategy
Content-addressable caching using blake3:
```python
cache_key = blake3(source_content + preset_id + persona_version + prompt_version + model_id)
cache_path = .clara_cache/{cache_key[:8]}/{cache_key}.json
```

## Audio Pipeline
- **TTS Routing**: Clara → OpenVoice (emotion), Host/Analyst → XTTS-v2 (speed)
- **Quality Standards**: -16 LUFS normalization, no clipping, natural pauses
- **Format**: MP3 output with optional WAV intermediate files

## Testing Strategy
- **Contract Tests**: JSON schema validation for all data models
- **Integration Tests**: Real OpenAI API calls, actual TTS engines, file system
- **E2E Tests**: Full pipeline from Markdown to MP3 with validation
- **TDD Required**: Tests written first, must fail, then implement

## Configuration Management
Layered configuration priority:
1. CLI arguments (`--preset`, `--model`)
2. `.clara-voice.toml` (project directory)
3. `~/.config/clara-voice/config.toml` (user)
4. Environment variables (`CLARA_*`)
5. Built-in defaults

## Code Style Conventions
- Use type hints throughout (enforced by mypy)
- Pydantic models for all data structures
- Structured logging with structlog (JSON output)
- Error handling with custom exception hierarchy
- Async/await for I/O operations where beneficial

## Recent Changes
- 002-develop-claravoice-a: Initial ClaraVoice podcast pipeline implementation

<!-- MANUAL ADDITIONS START -->
<!-- Add project-specific guidance here -->
<!-- MANUAL ADDITIONS END -->