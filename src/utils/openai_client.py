"""OpenAI client wrapper with POML prompt support and caching."""

import os
import json
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel

from .file_ops import FileOperations
from ..models.cache import CacheEntry, CacheEntryType


class PromptTemplate(BaseModel):
    """POML prompt template structure."""
    
    name: str
    version: str
    description: Optional[str] = None
    model: str = "gpt-4o"
    max_tokens: Optional[int] = None
    temperature: float = 0.7
    system_prompt: Optional[str] = None
    user_prompt_template: str
    variables: Dict[str, str] = {}
    examples: List[Dict[str, str]] = []


class OpenAIResponse(BaseModel):
    """Structured OpenAI API response."""
    
    content: str
    model: str
    usage: Dict[str, int]
    finish_reason: str
    created_at: datetime
    cached: bool = False
    cache_key: Optional[str] = None


class OpenAIClient:
    """OpenAI client with caching and POML prompt support."""
    
    def __init__(self, api_key: Optional[str] = None, project_root: Optional[Path] = None):
        """Initialize OpenAI client.
        
        Args:
            api_key: OpenAI API key (uses OPENAI_API_KEY env var if not provided)
            project_root: Project root for caching (uses current dir if not provided)
        """
        self.client = OpenAI(api_key=api_key or os.getenv('OPENAI_API_KEY'))
        
        if project_root is None:
            project_root = Path.cwd()
        
        self.file_ops = FileOperations(project_root)
        self.cache_enabled = True
        self.default_model = "gpt-4o"
    
    def load_prompt_template(self, template_path: Path) -> PromptTemplate:
        """Load POML prompt template from file."""
        try:
            template_data = self.file_ops.read_yaml_file(template_path)
            return PromptTemplate(**template_data)
        except Exception as e:
            raise ValueError(f"Failed to load prompt template from {template_path}: {e}")
    
    def render_prompt(self, template: PromptTemplate, variables: Dict[str, Any]) -> tuple[str, str]:
        """Render prompt template with variables.
        
        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        # Merge template variables with provided variables
        all_variables = {**template.variables, **variables}
        
        # Render system prompt
        system_prompt = ""
        if template.system_prompt:
            system_prompt = template.system_prompt.format(**all_variables)
        
        # Render user prompt
        user_prompt = template.user_prompt_template.format(**all_variables)
        
        return system_prompt, user_prompt
    
    def _generate_cache_key(
        self, 
        model: str, 
        messages: List[Dict[str, str]], 
        temperature: float,
        max_tokens: Optional[int]
    ) -> str:
        """Generate cache key for request."""
        cache_data = {
            'model': model,
            'messages': messages,
            'temperature': temperature,
            'max_tokens': max_tokens
        }
        
        cache_json = json.dumps(cache_data, sort_keys=True)
        return self.file_ops.compute_content_hash(cache_json)
    
    def _load_cached_response(self, cache_key: str) -> Optional[OpenAIResponse]:
        """Load cached response if available."""
        if not self.cache_enabled:
            return None
        
        cache_path = self.file_ops.cache_dir / f"{cache_key}.json"
        
        if not cache_path.exists():
            return None
        
        try:
            cached_data = self.file_ops.read_json_file(cache_path)
            cached_data['cached'] = True
            cached_data['cache_key'] = cache_key
            return OpenAIResponse(**cached_data)
        except Exception:
            # Invalid cache file, ignore
            return None
    
    def _save_response_to_cache(self, cache_key: str, response: OpenAIResponse) -> None:
        """Save response to cache."""
        if not self.cache_enabled:
            return
        
        cache_path = self.file_ops.cache_dir / f"{cache_key}.json"
        
        try:
            # Don't cache the 'cached' flag itself
            cache_data = response.model_dump(exclude={'cached', 'cache_key'})
            self.file_ops.write_json_file(cache_path, cache_data)
        except Exception:
            # Cache write failed, continue without caching
            pass
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        use_cache: bool = True
    ) -> OpenAIResponse:
        """Make chat completion request with caching."""
        
        if model is None:
            model = self.default_model
        
        # Generate cache key
        cache_key = self._generate_cache_key(model, messages, temperature, max_tokens)
        
        # Try to load from cache
        if use_cache:
            cached_response = self._load_cached_response(cache_key)
            if cached_response:
                return cached_response
        
        # Make API request
        try:
            completion = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            # Create response object
            response = OpenAIResponse(
                content=completion.choices[0].message.content,
                model=completion.model,
                usage=completion.usage.model_dump(),
                finish_reason=completion.choices[0].finish_reason,
                created_at=datetime.now(),
                cached=False,
                cache_key=cache_key
            )
            
            # Cache the response
            if use_cache:
                self._save_response_to_cache(cache_key, response)
            
            return response
            
        except Exception as e:
            raise RuntimeError(f"OpenAI API request failed: {e}")
    
    def generate_with_template(
        self,
        template: Union[PromptTemplate, Path],
        variables: Dict[str, Any],
        use_cache: bool = True
    ) -> OpenAIResponse:
        """Generate content using a prompt template."""
        
        # Load template if path provided
        if isinstance(template, Path):
            template = self.load_prompt_template(template)
        
        # Render prompts
        system_prompt, user_prompt = self.render_prompt(template, variables)
        
        # Build messages
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": user_prompt})
        
        # Make request
        return self.chat_completion(
            messages=messages,
            model=template.model,
            temperature=template.temperature,
            max_tokens=template.max_tokens,
            use_cache=use_cache
        )
    
    def extract_facts(
        self,
        content: str,
        content_type: str = "markdown",
        use_cache: bool = True
    ) -> OpenAIResponse:
        """Extract key facts from content using a predefined template."""
        
        # This would typically use a POML template file
        # For now, using inline template
        template = PromptTemplate(
            name="fact_extraction",
            version="1.0",
            description="Extract key facts from content",
            model="gpt-4o",
            temperature=0.3,
            system_prompt="""You are an expert at extracting key facts and claims from educational content. 
Extract the most important factual statements, principles, and concrete examples.
Focus on information that would be valuable for creating a podcast.""",
            user_prompt_template="""Please analyze the following {content_type} content and extract:

1. Core claims and principles (max 10)
2. Key terms and definitions (max 8)
3. Concrete examples (max 5)
4. Important quotes that should not be changed

Return the results in JSON format with these keys:
- claims: array of objects with id, text, priority (critical/important/supporting), category
- terms: array of objects with term, definition
- examples: array of objects with type (good/bad/neutral), description
- must_not_change: array of exact quotes

Content to analyze:
{content}""",
            variables={"content_type": content_type}
        )
        
        return self.generate_with_template(
            template,
            {"content": content, "content_type": content_type},
            use_cache=use_cache
        )
    
    def generate_outline(
        self,
        facts_json: str,
        target_duration_minutes: int = 15,
        use_cache: bool = True
    ) -> OpenAIResponse:
        """Generate podcast outline from extracted facts."""
        
        template = PromptTemplate(
            name="outline_generation",
            version="1.0",
            description="Generate podcast outline from facts",
            model="gpt-4o",
            temperature=0.5,
            system_prompt="""You are a podcast producer creating engaging episode outlines.
Create a 3-act structure: Hook (attention-grabbing intro), Core (main content), Takeaways (summary and action items).
Each act should have multiple beats with clear goals and speaker assignments.""",
            user_prompt_template="""Create a {target_duration_minutes}-minute podcast outline using these extracted facts:

{facts_json}

Generate a JSON outline with:
- 3 acts (hook, core, takeaways)
- Each act has multiple beats
- Each beat specifies primary_speaker (host, clara, analyst, skeptic) and goals
- Include speaker_distribution percentages
- Map facts to specific beats

Target duration: {target_duration_minutes} minutes
Speakers available: host, clara (playful AI), analyst (technical), skeptic (questioning)""",
            variables={"target_duration_minutes": str(target_duration_minutes)}
        )
        
        return self.generate_with_template(
            template,
            {"facts_json": facts_json, "target_duration_minutes": target_duration_minutes},
            use_cache=use_cache
        )
    
    def generate_script(
        self,
        outline_json: str,
        facts_json: str,
        target_duration_minutes: int = 15,
        use_cache: bool = True
    ) -> OpenAIResponse:
        """Generate full dialogue script from outline and facts."""
        
        template = PromptTemplate(
            name="script_generation",
            version="1.0",
            description="Generate multi-voice dialogue script",
            model="gpt-4o",
            temperature=0.7,
            system_prompt="""You are a podcast script writer creating engaging multi-voice dialogue.
Each speaker has a distinct personality:
- Host: Energetic, guides conversation
- Clara: Playful AI with personality, makes complex topics accessible (15%+ of Clara's lines should be playful)
- Analyst: Technical expert, detailed explanations
- Skeptic: Questions assumptions, plays devil's advocate

Create natural dialogue blocks of 5-60 words each.""",
            user_prompt_template="""Generate a {target_duration_minutes}-minute podcast script using this outline and facts:

OUTLINE:
{outline_json}

FACTS:
{facts_json}

Create JSON with dialogue blocks array. Each block needs:
- speaker (host/clara/analyst/skeptic)
- style (energetic/playful/calm/probing/neutral)  
- text (5-60 words)
- act (1/2/3)
- beat_id (reference to outline beat)

Requirements:
- Clara must have 15%+ playful blocks (sass quota)
- Natural conversation flow
- Include facts from source material
- {target_duration_minutes} minute target""",
            variables={"target_duration_minutes": str(target_duration_minutes)}
        )
        
        return self.generate_with_template(
            template,
            {
                "outline_json": outline_json,
                "facts_json": facts_json,
                "target_duration_minutes": target_duration_minutes
            },
            use_cache=use_cache
        )
    
    def clear_cache(self, older_than_days: int = 7) -> int:
        """Clear cached responses older than specified days."""
        return self.file_ops.clean_cache(older_than_days)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        cache_files = list(self.file_ops.cache_dir.glob("*.json"))
        
        total_size = sum(f.stat().st_size for f in cache_files if f.is_file())
        
        return {
            "cache_enabled": self.cache_enabled,
            "cache_directory": str(self.file_ops.cache_dir),
            "cached_responses": len(cache_files),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }