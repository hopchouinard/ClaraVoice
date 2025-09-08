"""Markdown processing utilities for ClaraForge content."""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

import markdown
from markdown.extensions import toc, meta, codehilite, tables


@dataclass
class MarkdownSection:
    """A section of markdown content."""
    title: str
    level: int
    content: str
    line_start: int
    line_end: int
    subsections: List['MarkdownSection']


@dataclass
class MarkdownMetadata:
    """Extracted markdown metadata."""
    title: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None
    tags: List[str] = None
    description: Optional[str] = None
    custom_fields: Dict[str, Any] = None


class MarkdownProcessor:
    """ClaraForge markdown processing and content extraction."""
    
    def __init__(self):
        """Initialize markdown processor with extensions."""
        self.md = markdown.Markdown(
            extensions=[
                'meta',
                'toc',
                'codehilite',
                'tables',
                'fenced_code',
                'nl2br'
            ],
            extension_configs={
                'toc': {
                    'permalink': True,
                    'baselevel': 1
                },
                'codehilite': {
                    'css_class': 'highlight',
                    'use_pygments': False  # Use CSS for highlighting
                }
            }
        )
    
    def parse_file(self, file_path: Path) -> Tuple[str, MarkdownMetadata, List[MarkdownSection]]:
        """Parse markdown file and extract content, metadata, and structure."""
        try:
            content = file_path.read_text(encoding='utf-8')
            return self.parse_content(content)
        except Exception as e:
            raise IOError(f"Failed to read markdown file {file_path}: {e}")
    
    def parse_content(self, content: str) -> Tuple[str, MarkdownMetadata, List[MarkdownSection]]:
        """Parse markdown content and extract HTML, metadata, and sections."""
        # Process with markdown
        html = self.md.convert(content)
        
        # Extract metadata
        metadata = self._extract_metadata()
        
        # Parse sections from content
        sections = self._parse_sections(content)
        
        # Reset markdown processor for next use
        self.md.reset()
        
        return html, metadata, sections
    
    def _extract_metadata(self) -> MarkdownMetadata:
        """Extract metadata from markdown processor."""
        meta = getattr(self.md, 'Meta', {})
        
        # Convert meta values (which are lists) to appropriate types
        def get_meta_value(key: str, default=None):
            value = meta.get(key, [default])
            return value[0] if value else default
        
        def get_meta_list(key: str) -> List[str]:
            value = meta.get(key, [])
            if isinstance(value, list):
                return value
            return [str(value)] if value else []
        
        # Extract standard fields
        metadata = MarkdownMetadata(
            title=get_meta_value('title'),
            author=get_meta_value('author'),
            date=get_meta_value('date'),
            description=get_meta_value('description'),
            tags=get_meta_list('tags'),
        )
        
        # Extract custom fields
        standard_fields = {'title', 'author', 'date', 'description', 'tags'}
        custom_fields = {}
        
        for key, value in meta.items():
            if key not in standard_fields:
                custom_fields[key] = value[0] if len(value) == 1 else value
        
        if custom_fields:
            metadata.custom_fields = custom_fields
        
        return metadata
    
    def _parse_sections(self, content: str) -> List[MarkdownSection]:
        """Parse markdown content into hierarchical sections."""
        lines = content.split('\n')
        sections = []
        current_section = None
        current_content = []
        
        for i, line in enumerate(lines):
            # Check for heading
            heading_match = re.match(r'^(#{1,6})\s+(.+)', line.strip())
            
            if heading_match:
                # Save previous section if exists
                if current_section:
                    current_section.content = '\n'.join(current_content).strip()
                    current_section.line_end = i - 1
                    sections.append(current_section)
                
                # Start new section
                level = len(heading_match.group(1))
                title = heading_match.group(2).strip()
                
                current_section = MarkdownSection(
                    title=title,
                    level=level,
                    content="",
                    line_start=i,
                    line_end=i,
                    subsections=[]
                )
                current_content = []
            else:
                # Add line to current section content
                if current_section:
                    current_content.append(line)
        
        # Save last section
        if current_section:
            current_section.content = '\n'.join(current_content).strip()
            current_section.line_end = len(lines) - 1
            sections.append(current_section)
        
        # Build hierarchical structure
        return self._build_section_hierarchy(sections)
    
    def _build_section_hierarchy(self, flat_sections: List[MarkdownSection]) -> List[MarkdownSection]:
        """Build hierarchical structure from flat section list."""
        if not flat_sections:
            return []
        
        result = []
        section_stack = []
        
        for section in flat_sections:
            # Pop sections from stack that are at same or higher level
            while section_stack and section_stack[-1].level >= section.level:
                section_stack.pop()
            
            # Add to parent's subsections if there's a parent
            if section_stack:
                section_stack[-1].subsections.append(section)
            else:
                # Top-level section
                result.append(section)
            
            # Add to stack for potential children
            section_stack.append(section)
        
        return result
    
    def extract_text_content(self, content: str) -> str:
        """Extract plain text from markdown content."""
        # Remove markdown syntax
        # This is a simplified approach - for production use python-markdown with a text renderer
        
        # Remove code blocks first
        content = re.sub(r'```[\s\S]*?```', '', content)
        content = re.sub(r'`[^`]*`', '', content)
        
        # Remove headers
        content = re.sub(r'^#{1,6}\s+', '', content, flags=re.MULTILINE)
        
        # Remove links but keep text
        content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)
        
        # Remove images
        content = re.sub(r'!\[[^\]]*\]\([^\)]+\)', '', content)
        
        # Remove emphasis markers
        content = re.sub(r'\*\*([^*]+)\*\*', r'\1', content)
        content = re.sub(r'\*([^*]+)\*', r'\1', content)
        content = re.sub(r'_([^_]+)_', r'\1', content)
        
        # Remove list markers
        content = re.sub(r'^\s*[-*+]\s+', '', content, flags=re.MULTILINE)
        content = re.sub(r'^\s*\d+\.\s+', '', content, flags=re.MULTILINE)
        
        # Clean up whitespace
        content = re.sub(r'\n\s*\n', '\n\n', content)
        content = content.strip()
        
        return content
    
    def extract_key_facts(self, content: str) -> List[str]:
        """Extract potential key facts from markdown content."""
        facts = []
        
        # Find bullet points and numbered lists
        bullet_points = re.findall(r'^\s*[-*+]\s+(.+)', content, re.MULTILINE)
        numbered_items = re.findall(r'^\s*\d+\.\s+(.+)', content, re.MULTILINE)
        
        facts.extend(bullet_points)
        facts.extend(numbered_items)
        
        # Find sentences with strong emphasis or code
        emphasized = re.findall(r'\*\*([^*]+)\*\*', content)
        code_snippets = re.findall(r'`([^`]+)`', content)
        
        facts.extend(emphasized)
        facts.extend(code_snippets)
        
        # Clean up facts
        cleaned_facts = []
        for fact in facts:
            cleaned = fact.strip()
            if len(cleaned) > 10 and len(cleaned) < 200:  # Reasonable fact length
                cleaned_facts.append(cleaned)
        
        return cleaned_facts
    
    def extract_code_blocks(self, content: str) -> List[Dict[str, str]]:
        """Extract code blocks with language information."""
        code_blocks = []
        
        # Find fenced code blocks
        fenced_pattern = r'```(\w+)?\n([\s\S]*?)```'
        
        for match in re.finditer(fenced_pattern, content):
            language = match.group(1) or 'text'
            code = match.group(2).strip()
            
            if code:
                code_blocks.append({
                    'language': language,
                    'code': code,
                    'line_start': content[:match.start()].count('\n') + 1
                })
        
        # Find indented code blocks (4+ spaces)
        lines = content.split('\n')
        in_code_block = False
        current_code = []
        start_line = 0
        
        for i, line in enumerate(lines):
            if line.startswith('    ') and line.strip():
                if not in_code_block:
                    in_code_block = True
                    start_line = i + 1
                current_code.append(line[4:])  # Remove 4-space indent
            else:
                if in_code_block and current_code:
                    code_blocks.append({
                        'language': 'text',
                        'code': '\n'.join(current_code),
                        'line_start': start_line
                    })
                    current_code = []
                in_code_block = False
        
        # Handle final code block
        if in_code_block and current_code:
            code_blocks.append({
                'language': 'text',
                'code': '\n'.join(current_code),
                'line_start': start_line
            })
        
        return code_blocks
    
    def find_section_by_title(self, sections: List[MarkdownSection], title: str) -> Optional[MarkdownSection]:
        """Find section by title (case-insensitive)."""
        title_lower = title.lower()
        
        def search_recursive(section_list: List[MarkdownSection]) -> Optional[MarkdownSection]:
            for section in section_list:
                if section.title.lower() == title_lower:
                    return section
                
                # Search subsections
                result = search_recursive(section.subsections)
                if result:
                    return result
            
            return None
        
        return search_recursive(sections)
    
    def get_table_of_contents(self, sections: List[MarkdownSection]) -> List[Dict[str, Any]]:
        """Generate table of contents from sections."""
        toc = []
        
        def add_to_toc(section_list: List[MarkdownSection], parent_toc: List[Dict[str, Any]]):
            for section in section_list:
                toc_entry = {
                    'title': section.title,
                    'level': section.level,
                    'line_start': section.line_start,
                    'line_end': section.line_end,
                    'children': []
                }
                
                if section.subsections:
                    add_to_toc(section.subsections, toc_entry['children'])
                
                parent_toc.append(toc_entry)
        
        add_to_toc(sections, toc)
        return toc
    
    def estimate_reading_time(self, content: str, words_per_minute: int = 200) -> float:
        """Estimate reading time in minutes for content."""
        text = self.extract_text_content(content)
        word_count = len(text.split())
        return word_count / words_per_minute
    
    def validate_content_structure(self, sections: List[MarkdownSection]) -> List[str]:
        """Validate markdown content structure and return warnings."""
        warnings = []
        
        if not sections:
            warnings.append("No sections found - consider adding headings")
            return warnings
        
        # Check heading hierarchy
        prev_level = 0
        for section in sections:
            if section.level > prev_level + 1:
                warnings.append(f"Heading level jump from h{prev_level} to h{section.level} at '{section.title}'")
            prev_level = section.level
        
        # Check for very short sections
        for section in sections:
            if len(section.content.strip()) < 50:
                warnings.append(f"Very short section: '{section.title}'")
        
        # Check for very long sections without subsections
        for section in sections:
            if len(section.content.strip()) > 2000 and not section.subsections:
                warnings.append(f"Very long section without subsections: '{section.title}'")
        
        return warnings