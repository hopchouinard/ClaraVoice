"""ClaraVoice CLI main application."""

import sys
from pathlib import Path
from typing import Optional, List

import typer
from rich import print
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..services import ExtractService, OutlineService, ScriptService, ProduceService, ProductionConfig
from ..models.episode import PresetId
from ..utils import FileOperations

# Create Typer app
app = typer.Typer(
    name="claravoice",
    help="🎙️ ClaraVoice: Multi-voice podcast generation from ClaraForge content",
    add_completion=False,
    rich_markup_mode="rich"
)

# Global console for rich output
console = Console()


def get_project_root() -> Path:
    """Get project root directory."""
    # Try to find project root by looking for pyproject.toml
    current = Path.cwd()
    while current.parent != current:
        if (current / "pyproject.toml").exists():
            return current
        current = current.parent
    
    # Fallback to current directory
    return Path.cwd()


@app.command()
def extract(
    source: Path = typer.Argument(..., help="Path to ClaraForge markdown file"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output path for fact pack JSON"),
    cache: bool = typer.Option(True, "--cache/--no-cache", help="Use OpenAI response caching"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output")
):
    """📝 Extract facts from ClaraForge markdown content."""
    
    if not source.exists():
        console.print(f"❌ Source file not found: {source}", style="red")
        raise typer.Exit(1)
    
    try:
        project_root = get_project_root()
        extract_service = ExtractService(project_root)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Extracting facts...", total=None)
            
            fact_pack_path = extract_service.extract_and_save(
                source, output, use_cache=cache
            )
            
            progress.update(task, description="✅ Extraction complete")
        
        # Load saved fact pack for stats
        file_ops = FileOperations(project_root)
        fact_pack = file_ops.load_pydantic_model(fact_pack_path, extract_service.extract_service.FactPack)
        
        # Display results
        stats = extract_service.get_extraction_stats(fact_pack)
        warnings = extract_service.validate_extraction(fact_pack)
        
        console.print(Panel.fit(
            f"[green]Facts extracted successfully![/green]\n"
            f"📄 Output: {fact_pack_path}\n"
            f"📊 Claims: {stats['total_claims']} | Terms: {stats['total_terms']} | Examples: {stats['total_examples']}\n"
            f"🎯 Confidence: {stats['extraction_confidence']:.1%}",
            title="📝 Fact Extraction"
        ))
        
        if warnings and verbose:
            console.print("\n⚠️ [yellow]Warnings:[/yellow]")
            for warning in warnings:
                console.print(f"  • {warning}")
    
    except Exception as e:
        console.print(f"❌ Extraction failed: {e}", style="red")
        if verbose:
            console.print_exception()
        raise typer.Exit(1)


@app.command()
def outline(
    facts: Path = typer.Argument(..., help="Path to fact pack JSON file"),
    duration: int = typer.Option(15, "--duration", "-d", help="Target duration in minutes"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output path for outline JSON"),
    cache: bool = typer.Option(True, "--cache/--no-cache", help="Use OpenAI response caching"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output")
):
    """📋 Generate podcast outline from fact pack."""
    
    if not facts.exists():
        console.print(f"❌ Fact pack file not found: {facts}", style="red")
        raise typer.Exit(1)
    
    try:
        project_root = get_project_root()
        outline_service = OutlineService(project_root)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Generating outline...", total=None)
            
            outline_obj = outline_service.generate_outline_from_file(
                facts, duration, use_cache=cache
            )
            
            # Save outline
            if output is None:
                output = project_root / "output" / "outlines" / f"outline_{duration}min.json"
            
            file_ops = FileOperations(project_root) 
            file_ops.save_pydantic_model(outline_obj, output, pretty=True)
            
            progress.update(task, description="✅ Outline complete")
        
        # Display results
        stats = outline_service.get_outline_stats(outline_obj)
        warnings = outline_service.validate_outline(outline_obj)
        
        console.print(Panel.fit(
            f"[green]Outline generated successfully![/green]\n"
            f"📄 Output: {output}\n"
            f"📊 Acts: {stats['total_acts']} | Beats: {stats['total_beats']}\n"
            f"⏱️ Estimated: {stats['estimated_duration_minutes']} minutes",
            title="📋 Podcast Outline"
        ))
        
        if warnings and verbose:
            console.print("\n⚠️ [yellow]Warnings:[/yellow]")
            for warning in warnings:
                console.print(f"  • {warning}")
    
    except Exception as e:
        console.print(f"❌ Outline generation failed: {e}", style="red")
        if verbose:
            console.print_exception()
        raise typer.Exit(1)


@app.command()
def script(
    outline_file: Path = typer.Argument(..., help="Path to outline JSON file"),
    facts: Path = typer.Argument(..., help="Path to fact pack JSON file"),
    title: str = typer.Option("Podcast Episode", "--title", "-t", help="Episode title"),
    duration: int = typer.Option(15, "--duration", "-d", help="Target duration in minutes"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output path for script JSON"),
    cache: bool = typer.Option(True, "--cache/--no-cache", help="Use OpenAI response caching"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output")
):
    """🎭 Generate multi-voice dialogue script from outline and facts."""
    
    for file_path in [outline_file, facts]:
        if not file_path.exists():
            console.print(f"❌ File not found: {file_path}", style="red")
            raise typer.Exit(1)
    
    try:
        project_root = get_project_root()
        script_service = ScriptService(project_root)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Generating script...", total=None)
            
            script_obj = script_service.generate_script_from_files(
                outline_file, facts, title, duration, cache
            )
            
            # Save script
            if output is None:
                file_ops = FileOperations(project_root)
                safe_title = file_ops.safe_filename(title)
                output = project_root / "output" / "scripts" / f"script_{safe_title}.json"
            
            file_ops = FileOperations(project_root)
            file_ops.save_pydantic_model(script_obj, output, pretty=True)
            
            progress.update(task, description="✅ Script complete")
        
        # Display results
        stats = script_service.get_script_stats(script_obj)
        warnings = script_service.validate_script(script_obj)
        
        console.print(Panel.fit(
            f"[green]Script generated successfully![/green]\n"
            f"📄 Output: {output}\n"
            f"📊 Blocks: {stats['total_blocks']} | Words: {stats['total_words']}\n"
            f"⏱️ Estimated: {stats['estimated_duration_minutes']} minutes\n"
            f"🎭 Clara Sass: {stats['clara_sass_ratio']:.1%} {'✅' if stats['clara_sass_quota_met'] else '❌'}",
            title="🎭 Multi-voice Script"
        ))
        
        if warnings and verbose:
            console.print("\n⚠️ [yellow]Warnings:[/yellow]")
            for warning in warnings:
                console.print(f"  • {warning}")
    
    except Exception as e:
        console.print(f"❌ Script generation failed: {e}", style="red")
        if verbose:
            console.print_exception()
        raise typer.Exit(1)


@app.command()
def produce(
    source: Path = typer.Argument(..., help="Path to ClaraForge markdown file"),
    title: str = typer.Option("Podcast Episode", "--title", "-t", help="Episode title"),
    duration: int = typer.Option(15, "--duration", "-d", help="Target duration in minutes"),
    preset: PresetId = typer.Option(PresetId.DEFAULT, "--preset", "-p", help="Episode preset"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    cache: bool = typer.Option(True, "--cache/--no-cache", help="Use caching"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output")
):
    """🎬 Complete end-to-end production from markdown to podcast."""
    
    if not source.exists():
        console.print(f"❌ Source file not found: {source}", style="red")
        raise typer.Exit(1)
    
    try:
        project_root = get_project_root()
        
        config = ProductionConfig(
            target_duration_minutes=duration,
            preset_id=preset,
            use_cache=cache
        )
        
        produce_service = ProduceService(project_root)
        
        console.print(f"🎬 [bold blue]Starting complete production for '{title}'[/bold blue]")
        console.print(f"📁 Source: {source}")
        console.print(f"⏱️ Target: {duration} minutes")
        console.print(f"🎛️ Preset: {preset.value}")
        console.print()
        
        episode = produce_service.produce_complete_episode(
            source, title, config, output
        )
        
        console.print(Panel.fit(
            f"[green]🎉 Production completed successfully![/green]\n"
            f"📺 Episode: {episode.title}\n"
            f"🆔 ID: {episode.id}\n" 
            f"📊 Status: {episode.status.upper()}\n"
            f"📁 Output directory contains all artifacts",
            title="🎬 Complete Production"
        ))
    
    except Exception as e:
        console.print(f"❌ Production failed: {e}", style="red")
        if verbose:
            console.print_exception()
        raise typer.Exit(1)


@app.command()
def status(
    episode_dir: Path = typer.Argument(..., help="Path to episode output directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed information")
):
    """📊 Check production status and statistics."""
    
    if not episode_dir.exists():
        console.print(f"❌ Episode directory not found: {episode_dir}", style="red")
        raise typer.Exit(1)
    
    try:
        project_root = get_project_root()
        file_ops = FileOperations(project_root)
        
        # Load episode metadata
        episode_file = episode_dir / "episode.json"
        if not episode_file.exists():
            console.print("❌ No episode metadata found", style="red")
            raise typer.Exit(1)
        
        from ..models.episode import Episode
        episode = file_ops.load_pydantic_model(episode_file, Episode)
        
        # Create status table
        table = Table(title=f"📊 Episode Status: {episode.title}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("ID", str(episode.id))
        table.add_row("Status", episode.status.upper())
        table.add_row("Created", episode.created_at.strftime("%Y-%m-%d %H:%M:%S"))
        table.add_row("Updated", episode.updated_at.strftime("%Y-%m-%d %H:%M:%S"))
        table.add_row("Target Duration", f"{episode.duration_target_seconds / 60:.1f} minutes")
        
        if episode.quality_metrics:
            table.add_row("LUFS", f"{episode.quality_metrics.lufs:.1f}")
            table.add_row("Peak dB", f"{episode.quality_metrics.peak_db:.1f}")
            table.add_row("Actual Duration", f"{episode.quality_metrics.duration_actual_seconds}s")
        
        console.print(table)
        
        # Show artifact status if verbose
        if verbose:
            artifacts_table = Table(title="📁 Production Artifacts")
            artifacts_table.add_column("Artifact", style="cyan")
            artifacts_table.add_column("Status", style="green")
            artifacts_table.add_column("Size", style="yellow")
            
            artifacts = [
                ("Fact Pack", "fact_pack.json"),
                ("Outline", "outline.json"),
                ("Script", "script.json"),
                ("Report", "production_report.json"),
                ("Summary", "README.md")
            ]
            
            for name, filename in artifacts:
                file_path = episode_dir / filename
                if file_path.exists():
                    size_mb = file_path.stat().st_size / 1024 / 1024
                    artifacts_table.add_row(name, "✅ Exists", f"{size_mb:.2f} MB")
                else:
                    artifacts_table.add_row(name, "❌ Missing", "-")
            
            console.print(artifacts_table)
    
    except Exception as e:
        console.print(f"❌ Status check failed: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def validate(
    episode_dir: Path = typer.Argument(..., help="Path to episode output directory"),
    fix: bool = typer.Option(False, "--fix", help="Attempt to fix validation issues"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed validation")
):
    """✅ Validate episode production quality and compliance."""
    
    if not episode_dir.exists():
        console.print(f"❌ Episode directory not found: {episode_dir}", style="red")
        raise typer.Exit(1)
    
    try:
        project_root = get_project_root()
        file_ops = FileOperations(project_root)
        
        # Load all artifacts for validation
        artifacts = {}
        
        # Try to load each artifact
        artifact_files = {
            "fact_pack": ("fact_pack.json", "FactPack"),
            "outline": ("outline.json", "Outline"), 
            "script": ("script.json", "Script")
        }
        
        for artifact_name, (filename, model_name) in artifact_files.items():
            file_path = episode_dir / filename
            if file_path.exists():
                # Load appropriate model
                if model_name == "FactPack":
                    from ..models.fact_pack import FactPack
                    artifacts[artifact_name] = file_ops.load_pydantic_model(file_path, FactPack)
                elif model_name == "Outline":
                    from ..models.outline import Outline
                    artifacts[artifact_name] = file_ops.load_pydantic_model(file_path, Outline)
                elif model_name == "Script":
                    from ..models.script import Script
                    artifacts[artifact_name] = file_ops.load_pydantic_model(file_path, Script)
        
        # Run validations
        all_warnings = []
        
        if "fact_pack" in artifacts:
            extract_service = ExtractService(project_root)
            warnings = extract_service.validate_extraction(artifacts["fact_pack"])
            all_warnings.extend([f"Extraction: {w}" for w in warnings])
        
        if "outline" in artifacts:
            outline_service = OutlineService(project_root)
            warnings = outline_service.validate_outline(artifacts["outline"])
            all_warnings.extend([f"Outline: {w}" for w in warnings])
        
        if "script" in artifacts:
            script_service = ScriptService(project_root)
            warnings = script_service.validate_script(artifacts["script"])
            all_warnings.extend([f"Script: {w}" for w in warnings])
        
        # Display results
        if not all_warnings:
            console.print(Panel.fit(
                "[green]✅ All validations passed![/green]\n"
                "Episode meets quality standards.",
                title="✅ Validation Results"
            ))
        else:
            console.print(Panel.fit(
                f"[yellow]⚠️ Found {len(all_warnings)} issues[/yellow]\n"
                "Review warnings below for improvement opportunities.",
                title="⚠️ Validation Results"  
            ))
            
            for warning in all_warnings:
                console.print(f"  • {warning}")
        
        return len(all_warnings) == 0
    
    except Exception as e:
        console.print(f"❌ Validation failed: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def list_episodes(
    output_dir: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory to scan")
):
    """📂 List all produced episodes."""
    
    project_root = get_project_root()
    
    if output_dir is None:
        output_dir = project_root / "output"
    
    if not output_dir.exists():
        console.print("📂 No episodes found", style="yellow")
        return
    
    try:
        episodes = []
        
        # Scan for episode directories
        for item in output_dir.iterdir():
            if item.is_dir():
                episode_file = item / "episode.json"
                if episode_file.exists():
                    try:
                        file_ops = FileOperations(project_root)
                        from ..models.episode import Episode
                        episode = file_ops.load_pydantic_model(episode_file, Episode)
                        episodes.append((episode, item))
                    except:
                        continue  # Skip invalid episodes
        
        if not episodes:
            console.print("📂 No valid episodes found", style="yellow")
            return
        
        # Sort by creation date
        episodes.sort(key=lambda x: x[0].created_at, reverse=True)
        
        # Create table
        table = Table(title="📂 ClaraVoice Episodes")
        table.add_column("Title", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Duration", style="yellow")
        table.add_column("Created", style="blue")
        table.add_column("Directory", style="dim")
        
        for episode, episode_dir in episodes:
            duration_min = episode.duration_target_seconds / 60 if episode.duration_target_seconds else 0
            
            table.add_row(
                episode.title,
                episode.status.upper(),
                f"{duration_min:.1f}m",
                episode.created_at.strftime("%Y-%m-%d"),
                episode_dir.name
            )
        
        console.print(table)
    
    except Exception as e:
        console.print(f"❌ Failed to list episodes: {e}", style="red")
        raise typer.Exit(1)


@app.command()
def version():
    """🔖 Show ClaraVoice version information."""
    
    console.print(Panel.fit(
        "[bold blue]🎙️ ClaraVoice[/bold blue]\n"
        "Version: 1.0.0\n"
        "Multi-voice podcast generation from ClaraForge content\n\n"
        "[dim]Built with OpenAI GPT, OpenVoice V2, and modern Python[/dim]",
        title="🔖 Version"
    ))


# Add aliases for common commands
app.command(name="gen-facts", hidden=True)(extract)
app.command(name="gen-outline", hidden=True)(outline) 
app.command(name="gen-script", hidden=True)(script)


if __name__ == "__main__":
    app()