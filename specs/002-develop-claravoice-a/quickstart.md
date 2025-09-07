# ClaraVoice Quickstart Guide

## Installation

```bash
# Install ClaraVoice CLI
pip install clara-voice

# Verify installation
clara-voice --version

# Check environment setup
clara-voice doctor
```

## Initial Setup

```bash
# Initialize configuration in current directory
clara-voice init

# This creates:
# .clara-voice.toml    (configuration)
# personas/            (voice reference files)
# templates/           (prompt templates)
# .clara_cache/        (content-hash cache)
```

## Basic Usage: Single Episode

### 1. One-Command Build
Transform a training document into a complete podcast episode:

```bash
clara-voice build --src training/context-is-king.md
```

**Expected Output**:
```
✓ Deriving facts from source (1.2s)
✓ Generating outline (0.8s) 
✓ Creating script via API (12.3s) [cached: no]
✓ Validating script (0.5s) - 100% claims coverage, sass quota met
✓ Converting to narration markup (0.3s)
✓ Rendering audio locally (47.2s)
✓ Episode complete: training/context-is-king.mp3 (14m 23s)

Artifacts created:
- context-is-king.script.json
- context-is-king.narr.md  
- context-is-king.mp3
- context-is-king.manifest.json
```

### 2. Step-by-Step Process
Run individual pipeline stages for debugging or customization:

```bash
# Extract facts and claims
clara-voice derive --src training/context-is-king.md --out context.fact.json

# Generate 3-act outline
clara-voice outline --src context.fact.json --out context.outline.json

# Generate multi-voice script (API call)
clara-voice script --fact context.fact.json --outline context.outline.json --out context.script.json

# Validate script quality
clara-voice lint --src context.script.json --fail-on-warn

# Convert to narration markup
clara-voice narr --src context.script.json --out context.narr.md

# Render audio locally
clara-voice render --src context.narr.md --out context.mp3
```

## Advanced Usage

### Batch Processing
Process multiple training documents efficiently:

```bash
# Process entire directory (only changed files)
clara-voice build --src training/ --changed-only

# Process specific files
clara-voice build --src training/file1.md,training/file2.md
```

### Presets and Customization
Use different episode configurations:

```bash
# Use beginner-friendly preset (shorter, more explanatory)
clara-voice build --src training/advanced-topic.md --preset beginner-friendly

# Use expert-paced preset (longer, more technical depth)
clara-voice build --src training/basics.md --preset expert-paced

# Dry run to see plan and cost estimate
clara-voice build --src training/expensive-topic.md --dry-run
```

### Quality Control
Validate and debug generated content:

```bash
# Check script quality without rendering audio
clara-voice lint --src episode.script.json --verbose

# Compare script changes between versions
clara-voice diff --old episode.script.json --new episode-v2.script.json

# View cached artifacts
clara-voice cache list --filter context-is-king
```

### Publishing
Deliver completed episodes:

```bash
# Create GitHub PR with episode
clara-voice publish --src episode.mp3 --target github --repo org/podcast-site

# Upload to object storage
clara-voice publish --src episode.mp3 --target s3 --bucket podcast-episodes

# Update manifest for site integration
clara-voice publish --manifest-only --target local --path ./episodes.json
```

## Configuration Examples

### .clara-voice.toml
```toml
[general]
default_preset = "default"
cache_dir = ".clara_cache"
max_cache_age_days = 30

[api]
openai_model = "gpt-4"
max_tokens_per_episode = 8000
retry_attempts = 3

[personas.host]
engine = "xtts2"
voice_id = "energetic_host"
reference_audio = "personas/host-sample.wav"

[personas.clara]
engine = "openvoice"  
voice_id = "sassy_clara"
reference_audio = "personas/clara-sample.wav"
sass_quota_min = 0.15  # 15% of Clara's blocks must be playful

[audio]
target_lufs = -16
output_format = "mp3"
sample_rate = 22050

[publishing.github]
default_repo = "org/clara-forge-site"
pr_title_template = "🎧 New episode: {title}"
file_path_template = "static/audio/{content_hash}.mp3"
```

## Troubleshooting

### Common Issues

**Script Generation Fails Persona Validation**
```bash
# Error: Clara sass quota not met (0.08 < 0.15 required)
clara-voice lint --src episode.script.json --verbose

# Auto-rebalance personas (local editing)
clara-voice lint --src episode.script.json --fix --rebalance-personas
```

**Audio Quality Issues**
```bash
# Check TTS engine availability
clara-voice doctor --check-tts

# Test voice synthesis
clara-voice render --test-voice clara "This is a test of Clara's sassy voice."

# Re-render with different engine
clara-voice render --src episode.narr.md --engine openvoice --out episode-v2.mp3
```

**API Quota Exhausted**
```bash
# Check current usage
clara-voice cache stats --show-costs

# Process with smaller token budget
clara-voice script --src facts.json --max-tokens 4000 --confirm-cost

# Use cached results only (no API calls)
clara-voice build --src training.md --cache-only
```

**Cache Issues**
```bash
# Clear stale cache entries
clara-voice cache purge --older-than 7d

# Force regeneration (ignore cache)
clara-voice build --src training.md --no-cache

# Debug cache key
clara-voice cache explain --src training.md --preset default
```

## Integration Examples

### GitHub Actions CI
```yaml
name: Generate Podcast Episodes

on:
  push:
    paths: ['training/**/*.md']

jobs:
  episodes:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install ClaraVoice
      run: pip install clara-voice
      
    - name: Generate episodes
      run: |
        clara-voice build --src training/ --changed-only --json > results.json
        
    - name: Publish episodes
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      run: |
        clara-voice publish --manifest results.json --target github
```

### Local Development Workflow
```bash
# 1. Edit training document
vim training/new-topic.md

# 2. Test generation locally
clara-voice build --src training/new-topic.md --dry-run

# 3. Generate and review
clara-voice build --src training/new-topic.md
open new-topic.mp3  # Review audio quality

# 4. Check persona balance
clara-voice lint --src new-topic.script.json --verbose

# 5. Publish when satisfied  
clara-voice publish --src new-topic.mp3 --target github
```

## Performance Tips

- **Use `--changed-only`** for batch processing to skip unchanged files
- **Enable caching** (default) to avoid repeated API calls for same content
- **Use `--dry-run`** to estimate costs before expensive operations
- **Batch multiple episodes** rather than processing one-by-one
- **Use appropriate presets** - expert-paced episodes are faster to generate
- **Monitor cache size** and purge old entries regularly

## Getting Help

```bash
# General help
clara-voice --help

# Command-specific help
clara-voice build --help
clara-voice lint --help

# Environment diagnostics
clara-voice doctor --verbose

# Show configuration
clara-voice config show

# Debug mode
clara-voice build --src training.md --verbose --debug
```