import time
from typing import List, Dict, Any
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown
from rich.live import Live
from rich.table import Table

from agent import Agent, ManagerAgent, DeveloperAgent, TesterAgent
from workspace_env import WorkspaceEnv
import config

class Orchestrator:
    """
    Manages the multi-agent collaboration loop and handles beautiful console rendering.
    """
    def __init__(self, workspace: WorkspaceEnv):
        self.workspace = workspace
        self.console = Console()
        self.chat_history: List[Dict[str, str]] = []
        
        # Instantiate our agents
        self.manager = ManagerAgent()
        self.developer = DeveloperAgent()
        self.tester = TesterAgent()
        
        # Agent map
        self.agents: Dict[str, Agent] = {
            "Manager": self.manager,
            "Developer": self.developer,
            "Tester": self.tester
        }

    def _format_history_for_agent(self) -> str:
        """Formats the public chat history as a string for LLM input."""
        formatted = []
        for msg in self.chat_history:
            if msg["role"] == "system":
                formatted.append(f"[SYSTEM] {msg['content']}")
            else:
                formatted.append(f"[{msg['name']} ({msg['role']})]: {msg['content']}")
        return "\n".join(formatted)

    def display_thought(self, agent_name: str, thought: str):
        """Displays internal thoughts of an agent in a subtle console block."""
        if not thought:
            return
        panel = Panel(
            Text(thought, style="italic dim yellow"),
            title=f"🧠 {agent_name} - Internal Thought Process",
            title_align="left",
            border_style="yellow dim",
            padding=(0, 2)
        )
        self.console.print(panel)
        time.sleep(1) # Visual pacing

    def display_speech(self, agent_name: str, role: str, speech: str):
        """Displays public speech of an agent in a prominent colored panel."""
        color_map = {
            "Manager": "cyan",
            "Developer": "green",
            "Tester": "magenta"
        }
        color = color_map.get(agent_name, "white")
        
        # Format speech as Markdown if it contains lists/code
        content = Markdown(speech) if "\n" in speech else Text(speech)
        
        panel = Panel(
            content,
            title=f"💬 {agent_name} ({role})",
            title_align="left",
            border_style=color,
            padding=(1, 2)
        )
        self.console.print(panel)
        self.console.print() # spacing
        time.sleep(1.5) # Visual pacing

    def display_action(self, agent_name: str, action: Dict[str, Any], result: str):
        """Displays actions executed by the agent and their outcomes."""
        action_type = action.get("type", "none")
        filename = action.get("filename", "")
        
        if action_type == "none":
            return

        action_text = f"Action: {action_type.upper()}"
        if filename:
            action_text += f" on {filename}"

        # Setup action details
        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_row("[bold blue]Activity:[/]", action_text)
        
        if action_type == "write_file":
            preview = action['content'][:150] + "..." if len(action['content']) > 150 else action['content']
            table.add_row("[bold blue]Content Preview:[/]", f"[dim]{preview}[/]")
            
        if result:
            color = "green" if "Success" in result or "Exit code: 0" in result else "red"
            table.add_row("[bold blue]Result:[/]", f"[{color}]{result}[/]")

        panel = Panel(
            table,
            title=f"🛠️ System Operation - {agent_name}",
            title_align="left",
            border_style="blue",
            padding=(0, 2)
        )
        self.console.print(panel)
        self.console.print()
        time.sleep(1)

    def run_collaboration(self, goal: str, max_steps: int = 7):
        """
        Main execution loop. Alternates turns between Manager, Developer, and Tester.
        """
        self.console.print(Panel(
            Text(f"Goal: {goal}\nMode: {'SIMULATION' if config.SIMULATION_MODE else f'LIVE {config.PROVIDER.upper()} API ({config.DEFAULT_MODEL})'}", justify="center", style="bold green"),
            title="🚀 Starting Multi-Agent Session",
            border_style="green"
        ))
        self.console.print()

        # Step sequencing for the simulation/run
        # 1: Manager, 2: Developer, 3: Tester, 4: Manager, 5: Developer, 6: Tester, 7: Manager
        sequence = ["Manager", "Developer", "Tester", "Manager", "Developer", "Tester", "Manager"]
        
        for step in range(1, max_steps + 1):
            agent_name = sequence[(step - 1) % len(sequence)]
            agent = self.agents[agent_name]
            
            # Print turn indicator
            self.console.rule(f"[bold yellow]Step {step}/{max_steps}: {agent_name}'s Turn[/]")
            self.console.print()

            # Compile history for prompting
            history_str = self._format_history_for_agent()
            
            # Run one step for the agent
            with self.console.status(f"[bold color({step})] {agent_name} is processing...[/]", spinner="dots"):
                thought, speech, action, action_result = agent.step(history_str, goal, self.workspace, step)

            # Pacing for Free Tier API keys (max 5 requests per minute -> 12s interval)
            if not config.SIMULATION_MODE and step < max_steps:
                time.sleep(12)

            # 1. Show agent's internal thought process
            self.display_thought(agent_name, thought)
            
            # 2. Show agent's public statement
            if speech:
                self.display_speech(agent_name, agent.role, speech)
                # Add to chat history
                self.chat_history.append({
                    "role": "user" if agent_name != "Manager" else "assistant",
                    "name": agent_name,
                    "content": speech
                })

            # 3. Process actions on the workspace
            if action["type"] != "none":
                self.display_action(agent_name, action, action_result)
                
                # Add system output of actions to history so LLM can observe execution
                system_message = f"Agent {agent_name} executed {action['type']} on '{action['filename']}'. Result:\n{action_result}"
                self.chat_history.append({
                    "role": "system",
                    "name": "System",
                    "content": system_message
                })
                
            self.console.print()

        self.console.rule("[bold green]Collaboration Finished[/]")
        self.console.print()
        
        # Print final status
        files = self.workspace.list_files()
        self.console.print(f"[bold green]Session complete! Files created/modified in workspace: {files}[/]")
