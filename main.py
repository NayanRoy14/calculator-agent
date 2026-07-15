import sys
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

import config
from workspace_env import WorkspaceEnv
from orchestrator import Orchestrator

def main():
    # Force UTF-8 encoding for standard output and error on Windows
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    
    console = Console()
    
    # Render beautiful banner
    banner_text = Text()
    banner_text.append("🤖 Antigravity Multi-Agent Collaboration CLI 🤖\n", style="bold cyan")
    banner_text.append("Specialized AI Agents collaborating in real-time to achieve your goal.\n", style="italic")
    banner_text.append("-----------------------------------------------------------------\n", style="dim")
    
    if config.PROVIDER == "simulation":
        banner_text.append("💎 Mode: SIMULATION MODE (No API Key Required)\n", style="yellow bold")
        banner_text.append("To use live models, set GEMINI_API_KEY or OPENAI_API_KEY in a .env file.", style="dim")
    else:
        banner_text.append(f"🔥 Mode: LIVE {config.PROVIDER.upper()} API ({config.DEFAULT_MODEL})\n", style="green bold")
        banner_text.append("Agents will perform actual file writes and test executions.", style="dim")
        
    console.print(Panel(banner_text, border_style="cyan", expand=False))
    console.print()

    # Configure API client if in Live mode
    if not config.SIMULATION_MODE:
        try:
            config.init_ai()
            console.print(f"[green]✓ {config.PROVIDER.upper()} API successfully initialized.[/]")
        except Exception as e:
            console.print(f"[red]✗ Failed to initialize {config.PROVIDER.upper()} API: {str(e)}[/]")
            console.print("[yellow]Falling back to Simulation Mode.[/]")
            config.SIMULATION_MODE = True
            config.PROVIDER = "simulation"
        console.print()

    # Prompt user for goal
    console.print("[bold white]What goal should the AI agents work together to achieve?[/]")
    console.print("[dim]Suggestions: [/]")
    console.print("[dim] - 'Create a calculator in Python and test it'[/]")
    console.print("[dim] - 'Write a Number Guessing game and run verification tests'[/]")
    console.print()
    
    try:
        goal = input("Enter Goal > ").strip()
        if not goal:
            goal = "Create a calculator in Python and test it"
            console.print(f"[dim]No input received. Defaulting to: '{goal}'[/]")
            console.print()
            
        # Initialize workspace environment
        workspace = WorkspaceEnv(base_dir=".")
        
        # Initialize orchestrator
        orchestrator = Orchestrator(workspace)
        
        # Run collaboration loop
        orchestrator.run_collaboration(goal)
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Collaboration interrupted by user. Exiting...[/]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[bold red]An unexpected error occurred: {str(e)}[/]")
        sys.exit(1)

if __name__ == "__main__":
    main()
