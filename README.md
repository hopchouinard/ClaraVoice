# 🎙️ ClaraVoice

> **Multi-voice podcast generation from ClaraForge content**

Transform your technical documentation into engaging, professional-quality podcast episodes featuring natural AI conversations with distinctive personalities—all from a single command line interface.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Podcast Standard](https://img.shields.io/badge/audio--16%20LUFS-podcast%20standard-orange.svg)](https://www.itu.int/rec/R-REC-BS.1770/en)
[![TDD](https://img.shields.io/badge/development-TDD-red.svg)](tests/contract/)

---

## ✨ What is ClaraVoice?

ClaraVoice is an automated CLI pipeline that transforms ClaraForge Markdown documents into professional podcast episodes featuring natural conversations between four distinct AI personalities. It produces broadcast-ready audio with a single online API call per episode, keeping all audio generation local and costs predictable.

### 🎭 Meet the AI Personalities

| Persona | Role | Characteristics | Voice Style |
|---------|------|-----------------|-------------|
| **🎤 Host (Alex)** | Conversation Guide | Energetic, curious, facilitates discussion | Energetic, Neutral |
| **🤖 Clara** | Sassy AI Co-Host | Playful, witty, technically savvy *(15% sass quota enforced)* | Playful, Energetic |
| **📊 Analyst (Sam)** | Technical Expert | Calm, precise, data-driven explanations | Calm, Neutral |
| **🤔 Skeptic (Jordan)** | Critical Thinker | Probing, logical, challenges assumptions | Probing, Calm |

---

## 🚀 Quick Start

### Installation

```bash
# Clone and install
git clone <repository-url>
cd ClaraVoice
pip install -r requirements.txt

# Set up environment
export OPENAI_API_KEY="your-api-key-here"

# Verify installation
python claravoice.py version
```

### Your First Podcast in 60 Seconds

```bash
# Complete end-to-end production
python claravoice.py produce content/your-document.md 
  --title "Your Episode Title" 
  --duration 15
```

**Output**: Professional podcast episode with structured dialogue, quality validation, and broadcast-ready audio.

---

## 🏗️ Architecture

```
📁 ClaraVoice/
├── 🔬 src/models/          # Pydantic data models with validation
├── 🛠️ src/utils/           # Core utilities (audio, TTS, OpenAI, files)  
├── 🎯 src/services/        # Business logic services
├── 🖥️ src/cli/            # Typer-based CLI interface
└── ✅ tests/contract/      # TDD contract validation tests
```

### Core Models

- **Episode**: Production tracking with state transitions
- **FactPack**: Extracted content with claims, terms, examples
- **Outline**: 3-act structure with beats and speaker assignments
- **Script**: Multi-voice dialogue blocks with timing
- **Persona**: Speaker voice configuration and characteristics

### Pipeline Flow

```mermaid
graph LR
    A[📄 Markdown] --> B[📝 Extract Facts]
    B --> C[📋 Generate Outline]
    C --> D[🎭 Create Script]
    D --> E[🎤 Synthesize Audio]
    E --> F[🎧 Process Audio]
    F --> G[✅ Validate Quality]
    G --> H[🎉 Final Podcast]
```

---

## � Commands Reference

### Core Production Commands

#### `extract` - Intelligent Fact Extraction

```bash
python claravoice.py extract content/document.md [--output facts.json] [--verbose]
```

Extracts structured facts, claims, terms, and examples from ClaraForge markdown using AI analysis.

#### `outline` - 3-Act Structure Generation

```bash
python claravoice.py outline facts.json [--duration 15] [--output outline.json]
```

Creates engaging podcast structure with hook, core content, and takeaways sections.

#### `script` - Multi-Voice Dialogue Creation

```bash
python claravoice.py script outline.json facts.json [--title "Episode"] [--duration 15]
```

Generates natural conversations between AI personalities with enforced quality standards.

#### `produce` - Complete End-to-End Pipeline

```bash
python claravoice.py produce content/document.md \
  --title "Episode Title" \
  --duration 15 \
  --preset default
```

Full automation from source content to final podcast episode.

### Quality Assurance Commands

#### `validate` - Comprehensive Quality Checking

```bash
python claravoice.py validate output/episode_directory/ [--verbose] [--fix]
```

Validates content quality, persona adherence, audio standards, and Clara's sass quota.

#### `status` - Production Monitoring

```bash
python claravoice.py status output/episode_directory/
```

Shows production status, quality metrics, and artifact availability.

### Management Commands

#### `list-episodes` - Episode Overview

```bash
python claravoice.py list-episodes [--output output/]
```

Lists all produced episodes with status and metadata.

---

## 🎯 Key Features

### 🧠 **Intelligent Content Processing**

- **AI-Powered Extraction**: GPT-4 analyzes content to extract facts, definitions, and examples
- **Smart Caching**: Blake3 content-addressable cache prevents redundant API calls
- **Quality Validation**: Comprehensive checks ensure content meets podcast standards

### 🎭 **Multi-Voice Dialogue System**

- **Natural Conversations**: Four distinct AI personalities with authentic interaction patterns
- **Clara Sass Quota**: Enforced minimum 15% playful dialogue from Clara for brand consistency
- **Speaker Balance**: Automatic distribution prevents any single voice from dominating

### 🎧 **Professional Audio Production**

- **Broadcast Standards**: -16 LUFS loudness normalization for podcast distribution
- **Multiple TTS Engines**: OpenVoice V2, Edge TTS, system TTS with automatic fallback
- **Audio Processing**: Professional fade-ins, crossfades, and dynamic range optimization

### ⚡ **Predictable Cost Model**

- **Single API Call**: One OpenAI request per episode regardless of length
- **Local Audio**: All TTS synthesis runs locally—zero per-minute fees
- **Smart Caching**: Identical content reuses cached results indefinitely

### 📊 **Quality Assurance System**

- **100-Point Scoring**: Comprehensive quality metrics with detailed reporting
- **Contract Testing**: TDD approach with Pydantic model validation
- **Persona Validation**: Ensures character consistency and brand compliance

---

## 🔧 Configuration

### Environment Variables

```bash
# Required
OPENAI_API_KEY=your-openai-api-key

# TTS Configuration
TTS_ENGINE=openvoice_v2              # Primary TTS engine
TTS_FALLBACK_ENGINE=edge_tts         # Fallback option

# Audio Processing
AUDIO_SAMPLE_RATE=44100              # CD quality
AUDIO_TARGET_LUFS=-16.0              # Podcast standard
AUDIO_PEAK_LIMIT=-1.0                # Prevent clipping

# Performance
PROCESSING_THREADS=4                 # Parallel processing
CACHE_ENABLED=true                   # Smart caching
MAX_MEMORY_GB=8                      # Memory limit
```

### Episode Presets

| Preset | Duration | Characteristics | Use Case |
|--------|----------|-----------------|----------|
| `default` | 12-15 min | Balanced pace, moderate technical depth | General audiences |
| `beginner-friendly` | 10-12 min | Slower pace, more explanations | New learners |
| `expert-paced` | 18-25 min | Faster pace, deeper technical content | Advanced audiences |

---

## 📝 Content Guidelines

### Markdown Structure

```markdown
---
title: "Your Episode Title"
description: "Brief description for metadata"
tags: ["topic", "difficulty", "type"]
---

# Introduction
Brief overview and hook content...

## Key Concepts
### Concept 1
Detailed explanation with examples...

### Concept 2  
Another important concept...

## Advanced Topics
Technical details and implementation...

## Practical Applications
Real-world examples and use cases...

## Conclusion
Summary and key takeaways...
```

### Content Quality Guidelines

✅ **Recommended**:

- Clear hierarchical structure (H1, H2, H3)
- Concrete examples with context
- Technical accuracy with appropriate depth
- 500+ words for 10-minute episodes
- Balanced content progression

❌ **Avoid**:

- Single large section without structure
- Only bullet points without explanation
- Unclear or ambiguous language
- Insufficient concrete examples

---

## 🎧 Audio Engines

### OpenVoice V2 (Recommended)

- **Quality**: High-fidelity, natural voices
- **Customization**: Full persona voice configuration
- **License**: MIT (commercial-friendly)
- **Requirements**: GPU recommended for performance

### Microsoft Edge TTS

- **Quality**: Good quality, multiple voices  
- **Availability**: Internet connection required
- **License**: Free for development/testing
- **Languages**: Multiple languages and accents

### System TTS (Fallback)

- **Platforms**: macOS `say`, Windows SAPI
- **Quality**: Basic but reliable
- **Setup**: No additional configuration
- **Availability**: Always available offline

---

## ✅ Quality Standards

### Validation Scoring (100 Points)

| Category | Points | Criteria |
|----------|--------|----------|
| **Content Quality** | 30 | Facts, terms, examples sufficiency |
| **Structure Compliance** | 25 | 3-act format, beat distribution |
| **Script Standards** | 25 | Word counts, persona adherence |
| **Audio Quality** | 20 | LUFS, duration, peak levels |

### Quality Thresholds

- **🟢 Excellent (90-100)**: Broadcast-ready, publication approved
- **🟡 Good (70-89)**: Minor improvements recommended
- **🟠 Fair (50-69)**: Significant improvements required
- **🔴 Poor (<50)**: Major issues, regeneration required

### Clara Sass Quota Enforcement

```python
# Automatic validation ensures Clara maintains brand personality
sass_ratio = playful_clara_blocks / total_clara_blocks
required_minimum = 0.15  # 15% minimum sass quota

if sass_ratio < required_minimum:
    raise ValidationError("Clara sass quota not met")
```

---

## 🔄 Advanced Workflows

### Batch Processing

```bash
# Process multiple documents efficiently
for md_file in content/*.md; do
    python claravoice.py produce "$md_file" \
        --duration 15 \
        --preset default
done
```

### Quality-First Production

```bash
# Step-by-step with validation at each stage
python claravoice.py extract content.md --verbose
python claravoice.py validate-facts output/facts/*.json

python claravoice.py outline output/facts/*.json --verbose
python claravoice.py validate-outline output/outlines/*.json

python claravoice.py script outline.json facts.json --title "Episode"
python claravoice.py validate output/episodes/*/ --verbose
```

### Iterative Improvement

```bash
# Generate initial version
python claravoice.py produce content.md --title "Draft"

# Review validation feedback
python claravoice.py validate output/Draft_*/ --verbose

# Refine content based on warnings and regenerate
# (Edit content.md based on validation feedback)
python claravoice.py produce content.md --title "Refined" --no-cache
```

---

## 🐛 Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| **"Clara sass quota not met"** | <15% playful dialogue | Regenerate with `--no-cache` |
| **"Content too short"** | Insufficient source material | Add examples, expand explanations |
| **"Low quality score"** | Various validation failures | Review detailed validation report |
| **"TTS engine unavailable"** | Missing audio dependencies | Install Edge TTS or check system TTS |
| **"API rate limit"** | Too many requests | Enable caching, add delays |

### Debug Mode

```bash
# Enable comprehensive debugging
export DEBUG=true
export LOG_LEVEL=DEBUG

python claravoice.py produce content.md --verbose 2>&1 | tee debug.log
```

### Cache Management

```bash
# Check cache status
ls -la .claravoice/cache/

# Clear specific cache types  
rm .claravoice/cache/tts_*.wav    # Clear TTS cache
rm .claravoice/cache/*.json       # Clear OpenAI cache

# Force regeneration
python claravoice.py produce content.md --no-cache
```

---

## 🧪 Testing

### Contract Testing (TDD)

```bash
# Run contract validation tests
python -m pytest tests/contract/ -v

# Test specific models
python -m pytest tests/contract/test_episode_contract.py -v
```

### Model Validation

```bash
# Verify model loading
python -c "
from src.models.episode import Episode
from src.models.script import Script
print('✅ All models loaded successfully')
"
```

### Integration Testing

```bash
# Test full pipeline with sample content
python claravoice.py produce tests/fixtures/sample-content.md \
  --title "Test Episode" \
  --duration 10
```

---

## � Performance & Costs

### Typical Processing Times

| Stage | Duration | Notes |
|-------|----------|-------|
| **Fact Extraction** | 30-60s | OpenAI API call |
| **Outline Generation** | 15-30s | Local processing |
| **Script Creation** | 60-120s | Single OpenAI API call |
| **Audio Synthesis** | 2-5 min | Local TTS processing |
| **Audio Processing** | 30-60s | LUFS normalization |

### Cost Estimates (per 15-minute episode)

- **OpenAI API**: $0.50-$1.50 (single script generation call)
- **TTS Synthesis**: $0.00 (local processing)
- **Total Cost**: ~$1.00 per episode (predictable, one-time)

### Caching Benefits

```bash
# First generation: Full API costs
python claravoice.py produce content.md --title "Episode 1"

# Subsequent identical content: $0.00 (cached)
python claravoice.py produce content.md --title "Episode 1 Rerun"
```

---

## 🚀 Production Deployment

### CI/CD Integration

```yaml
# .github/workflows/podcast-generation.yml
name: Generate Podcast Episodes
on:
  push:
    paths: ['content/**/*.md']
    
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
        run: pip install -r requirements.txt
      - name: Generate episodes
        run: python claravoice.py produce content/ --changed-only
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "claravoice.py"]
```

### Environment Scaling

```bash
# Development
export TTS_ENGINE=system_tts
export AUDIO_SAMPLE_RATE=22050

# Production
export TTS_ENGINE=openvoice_v2
export AUDIO_SAMPLE_RATE=44100
export AUDIO_TARGET_LUFS=-16.0
```

---

## 🤝 Contributing

### Development Setup

```bash
# Clone and setup development environment
git clone <repository-url>
cd ClaraVoice
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest tests/ -v
```

### Code Standards

- **TDD Required**: Tests written first, approved, then implemented
- **Type Hints**: Full type annotations with mypy validation
- **Documentation**: Comprehensive docstrings and examples
- **Testing**: Contract tests for all Pydantic models

### Quality Gates

```bash
# Code formatting
black src/ tests/
isort src/ tests/

# Type checking
mypy src/

# Linting
flake8 src/ tests/

# Testing
pytest tests/ --cov=src
```

---

## 📚 Documentation

- **[User Guide](docs/User_Guide-ClaraVoice.md)**: Comprehensive usage guide
- **[API Reference](docs/api/)**: Detailed API documentation
- **[Architecture Guide](docs/architecture.md)**: System design and patterns
- **[Contributing Guide](CONTRIBUTING.md)**: Development guidelines

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🎯 Project Status

**Current Version**: 1.0.0  
**Development Status**: Alpha (Active Development)  
**Python Support**: 3.11+  
**Production Ready**: Beta (Quality Validation Phase)

### Recent Updates

- ✅ Complete CLI interface implementation
- ✅ Multi-voice dialogue generation system  
- ✅ Professional audio processing pipeline
- ✅ Comprehensive quality validation
- 🔄 TTS engine optimization (in progress)
- 📋 Publishing workflow enhancement (planned)

---

## 💡 Why ClaraVoice?

### The Problem

Creating engaging podcast content from technical documentation is time-consuming, expensive, and often results in monotonous single-voice narration that fails to engage audiences.

### The Solution

ClaraVoice automates the entire production pipeline while maintaining engaging, multi-personality conversations that make technical content accessible and entertaining.

### Key Benefits

🎯 **Predictable Costs**: One API call per episode, regardless of length  
⚡ **Rapid Production**: Minutes from markdown to podcast  
🎭 **Brand Consistency**: Enforced personality traits and quality standards  
🎧 **Professional Quality**: Broadcast-ready audio with industry standards  
📈 **Scalable**: Process entire content libraries efficiently  
🔄 **Reproducible**: Identical inputs produce identical outputs

---

**Transform your documentation into engaging conversations. Start creating with ClaraVoice today.**

```bash
python claravoice.py produce your-content.md --title "Your First Episode"
