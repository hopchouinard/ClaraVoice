# Data Model: ClaraVoice

## Core Entities

### Episode
Complete podcast production unit containing all metadata and production artifacts.

**Fields**:
- `id`: Unique identifier (UUID4)
- `title`: Episode title (extracted from source or generated)
- `content_hash`: blake3 hash of source markdown + preset + versions
- `source_path`: Path to source markdown file
- `preset_id`: Episode preset identifier ("default", "beginner-friendly", "expert-paced")
- `duration_target_seconds`: Target episode duration (720-900s for 12-15 minutes)
- `created_at`: ISO timestamp of creation
- `updated_at`: ISO timestamp of last modification
- `status`: Production status ("draft", "processing", "completed", "failed")
- `speakers_used`: List of speaker identifiers used in this episode
- `quality_metrics`: Audio quality measurements (LUFS, peak, duration)

**Relationships**:
- Has one Script
- Has one FactPack  
- Has one Outline
- Has one Manifest
- Has many CacheEntries

**State Transitions**:
```
draft → processing → completed
       ↘ failed
```

### Script  
Multi-voice dialogue structure representing the complete podcast episode.

**Fields**:
- `episode_id`: Reference to parent Episode
- `meta`: ScriptMeta containing title, duration_target, act_count
- `blocks`: List of DialogueBlock objects
- `word_count`: Total word count across all blocks
- `generated_at`: Timestamp of script generation
- `model_version`: OpenAI model used for generation
- `prompt_version`: POML template version identifier

**Validation Rules**:
- Total word count must be within preset range (1600-1900 for default)
- Each block ≤60 words
- Clara blocks must meet sass quota (minimum proportion marked "playful")
- All source claims must appear in at least one block

### DialogueBlock
Individual speaking turn within a script.

**Fields**:
- `speaker`: Speaker identifier ("host", "clara", "analyst", "skeptic")  
- `style`: Style annotation ("energetic", "playful", "calm", "probing", "neutral")
- `text`: Spoken text content (≤60 words)
- `act`: Act number (1=hook, 2=core, 3=takeaways)
- `beat_id`: Reference to outline beat that sourced this content
- `word_count`: Calculated word count
- `duration_estimate_seconds`: Estimated speaking duration

**Validation Rules**:
- Text length: 2-4 sentences, ≤60 words
- Speaker-style combinations must be valid per persona rules
- Text must not contain demeaning humor or inappropriate content

### FactPack
Distilled source content containing extracted facts and constraints.

**Fields**:
- `episode_id`: Reference to parent Episode
- `source_summary`: Brief summary of source content  
- `claims`: List of CoreClaim objects
- `terms`: List of KeyTerm objects
- `examples`: List of ConcreteExample objects  
- `must_not_change`: List of verbatim statements that cannot be modified
- `extracted_at`: Timestamp of extraction
- `extraction_confidence`: Quality score of extraction process

**Validation Rules**:
- Claims must be single sentences
- Terms must have clear definitions
- Must-not-change statements must be preserved exactly in final script

### CoreClaim
Individual factual assertion from source content.

**Fields**:
- `id`: Unique identifier within fact pack
- `text`: Single sentence claim
- `priority`: Importance level ("critical", "important", "supporting")
- `category`: Content category ("principle", "example", "process", "outcome")
- `source_line`: Line number in source markdown (for traceability)

### Outline
3-act structure prescribing speaker assignments and content flow.

**Fields**:
- `episode_id`: Reference to parent Episode
- `acts`: List of Act objects (hook, core, takeaways)
- `total_beats`: Count of narrative beats across all acts
- `speaker_distribution`: Calculated speaking time per speaker
- `fact_coverage`: Mapping of claims to beats

**Validation Rules**:
- Must have exactly 3 acts
- Each core claim must appear in at least one beat
- Speaker distribution should be balanced per preset rules

### Act
Major narrative division within an episode outline.

**Fields**:
- `number`: Act number (1, 2, or 3)
- `name`: Act name ("hook", "core", "takeaways")
- `goal`: Narrative objective for this act
- `beats`: List of Beat objects
- `duration_target_seconds`: Target duration for this act

### Beat
Individual narrative unit within an act.

**Fields**:
- `id`: Unique identifier within outline
- `act_number`: Parent act number
- `goal`: Specific objective for this beat
- `primary_speaker`: Main speaker for this beat
- `supporting_speakers`: Additional speakers in this beat
- `facts`: List of fact IDs that must be covered
- `notes`: Additional guidance for script generation

### Persona
Speaker characteristics and validation rules.

**Fields**:
- `speaker_id`: Unique speaker identifier
- `name`: Display name ("Host", "Clara", "Analyst", "Skeptic")
- `voice_config`: VoiceConfiguration for TTS
- `style_preferences`: Allowed style annotations
- `validation_rules`: PersonaValidationRules
- `description`: Character description for script generation

### VoiceConfiguration
TTS engine configuration for a specific persona.

**Fields**:
- `engine`: TTS engine identifier ("openvoice", "xtts2")
- `voice_id`: Engine-specific voice identifier
- `reference_audio_path`: Path to reference audio file (for cloning)
- `style_mappings`: Dictionary mapping abstract styles to engine parameters
- `processing_options`: Engine-specific processing parameters

### PersonaValidationRules
Validation constraints for maintaining persona consistency.

**Fields**:
- `min_sass_ratio`: Minimum proportion of "playful" blocks (Clara-specific)
- `max_words_per_block`: Maximum words per speaking turn
- `preferred_styles`: List of allowed style annotations
- `forbidden_content`: List of content patterns to reject
- `turn_frequency_target`: Target proportion of total speaking turns

### Manifest
Episode registry containing production metadata and integration data.

**Fields**:
- `episode_id`: Reference to parent Episode
- `title`: Episode title
- `duration_actual_seconds`: Actual produced duration
- `file_paths`: Dictionary of generated file paths
- `urls`: Dictionary of published URLs (if uploaded)
- `production_metadata`: ProductionMetadata object
- `integration_metadata`: Metadata for site integration

### ProductionMetadata
Technical details about episode production process.

**Fields**:
- `source_hash`: blake3 hash of source content
- `preset_used`: Preset identifier used
- `model_versions`: Dictionary of AI model versions used
- `prompt_versions`: Dictionary of prompt template versions
- `processing_duration_seconds`: Total processing time
- `cost_estimate_dollars`: Estimated API costs
- `quality_metrics`: Audio quality measurements

### CacheEntry
Persistent storage for generated artifacts keyed by content hash.

**Fields**:
- `cache_key`: blake3 hash of inputs (content + preset + versions)
- `artifact_type`: Type of cached artifact ("script", "fact_pack", "outline")
- `data`: JSON-serialized artifact data
- `created_at`: Cache entry timestamp
- `expires_at`: Optional expiration timestamp
- `access_count`: Number of times this entry was retrieved
- `last_accessed`: Timestamp of last access

**Validation Rules**:
- Cache key must be valid blake3 hash
- Artifact data must validate against appropriate schema
- Expired entries are automatically purged

## Data Flow

### Episode Creation Flow
```
Source Markdown → FactPack → Outline → Script → Audio → Manifest
                    ↓           ↓        ↓       ↓
                 Cache     Cache    Cache   Files
```

### Caching Strategy
```
cache_key = blake3(source_content + preset_id + persona_version + prompt_version + model_id)
cache_path = .clara_cache/{cache_key[:8]}/{cache_key}.json
```

### Validation Hierarchy
1. **Schema Validation**: JSON structure matches Pydantic models
2. **Business Logic**: Claims coverage, word counts, persona rules
3. **Quality Gates**: Audio standards, content safety, brand consistency

## Serialization Formats

### JSON Schema Export
All models export JSON Schema via Pydantic for contract testing and documentation.

### File Formats
- **Scripts**: `.script.json` (structured dialogue)
- **FactPacks**: `.fact.json` (extracted claims/terms) 
- **Outlines**: `.outline.json` (3-act structure)
- **Narration**: `.narr.md` (TTS markup)
- **Audio**: `.mp3/.wav` (final episodes)
- **Manifests**: `.manifest.json` (production metadata)

### API Contracts
Models define clear input/output contracts for each CLI command:
- `derive`: Markdown → FactPack JSON
- `outline`: FactPack → Outline JSON  
- `script`: FactPack + Outline → Script JSON
- `lint`: Script → ValidationReport
- `narr`: Script → Narration Markup
- `render`: Narration → Audio Files + RenderReport
- `build`: Markdown → Complete Episode (all artifacts)