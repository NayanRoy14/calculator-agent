import re
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Tuple
import config
from workspace_env import WorkspaceEnv

class Agent:
    def __init__(self, name: str, role: str, system_prompt: str):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt

    def _parse_response(self, text: str) -> Tuple[str, str, Dict[str, Any]]:
        """Parses the XML-like tags <thought>, <speech>, and <action> from agent response."""
        thought = ""
        speech = ""
        action = {"type": "none", "filename": "", "content": ""}

        # Extract thought
        thought_match = re.search(r"<thought>(.*?)</thought>", text, re.DOTALL | re.IGNORECASE)
        if thought_match:
            thought = thought_match.group(1).strip()

        # Extract speech
        speech_match = re.search(r"<speech>(.*?)</speech>", text, re.DOTALL | re.IGNORECASE)
        if speech_match:
            speech = speech_match.group(1).strip()

        # Extract action
        action_match = re.search(r'<action\s+type="([^"]+)"(?:\s+filename="([^"]+)")?>(.*?)</action>', text, re.DOTALL | re.IGNORECASE)
        if action_match:
            action_type = action_match.group(1).strip().lower()
            filename = action_match.group(2).strip() if action_match.group(2) else ""
            content = action_match.group(3).strip()
            action = {"type": action_type, "filename": filename, "content": content}
        else:
            # Fallback if XML parsing is slightly off
            action_tag_match = re.search(r"<action>(.*?)</action>", text, re.DOTALL | re.IGNORECASE)
            if action_tag_match:
                action = {"type": "write_file", "filename": "output.py", "content": action_tag_match.group(1).strip()}

        return thought, speech, action

    def _call_llm(self, prompt: str) -> str:
        """Helper to invoke active LLM provider (OpenAI or Gemini) with system instruction and prompt."""
        try:
            if config.PROVIDER == "openai":
                from openai import OpenAI
                client = OpenAI(api_key=config.OPENAI_API_KEY)
                response = client.chat.completions.create(
                    model=config.DEFAULT_MODEL,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": prompt}
                    ]
                )
                return response.choices[0].message.content
            elif config.PROVIDER == "gemini":
                import google.generativeai as genai
                model = genai.GenerativeModel(
                    model_name=config.DEFAULT_MODEL,
                    system_instruction=self.system_prompt
                )
                response = model.generate_content(prompt)
                return response.text
            else:
                return "<thought>No active LLM provider found.</thought><speech>I don't have an AI backend configured.</speech>"
        except Exception as e:
            return f"<thought>Error calling LLM: {str(e)}. Falling back to simulation.</thought><speech>I encountered an error connecting to my brain.</speech><action type='none'></action>"

    def step(self, chat_history: str, goal: str, workspace: WorkspaceEnv, step_num: int) -> Tuple[str, str, Dict[str, Any], str]:
        """Executes one step of the agent's loop: Thinking, Speaking, and acting."""
        if config.SIMULATION_MODE:
            thought, speech, action = self._simulate_step(goal, workspace, step_num)
            response_text = f"<thought>{thought}</thought>\n<speech>{speech}</speech>\n"
            if action["type"] != "none":
                response_text += f"<action type=\"{action['type']}\" filename=\"{action['filename']}\">{action['content']}</action>"
            else:
                response_text += "<action type=\"none\"></action>"
        else:
            # Build actual prompt for the LLM
            prompt = f"""
Goal to achieve: {goal}

Current Workspace Files: {workspace.list_files()}

Chat History so far:
{chat_history}

Please analyze the progress, write down your thoughts in <thought>...</thought> (internal reasoning), your public message to the team in <speech>...</speech>, and any action you want to take on the files in <action type="action_type" filename="filename">content</action> (or <action type="none"></action> if no file operations are needed).
"""
            response_text = self._call_llm(prompt)
            thought, speech, action = self._parse_response(response_text)

        # Execute action in workspace if there is one
        action_result = ""
        if action["type"] == "write_file" and action["filename"]:
            action_result = workspace.write_file(action["filename"], action["content"])
        elif action["type"] == "read_file" and action["filename"]:
            action_result = workspace.read_file(action["filename"])
        elif action["type"] == "run_script" and action["filename"]:
            run_res = workspace.execute_python_script(action["filename"])
            action_result = f"Exit code: {run_res['exit_code']}\nStdout:\n{run_res['stdout']}\nStderr:\n{run_res['stderr']}"
        elif action["type"] == "delete_file" and action["filename"]:
            action_result = workspace.delete_file(action["filename"])
        elif action["type"] != "none":
            action_result = f"Error: Unknown action type '{action['type']}'"

        return thought, speech, action, action_result

    def _simulate_step(self, goal: str, workspace: WorkspaceEnv, step_num: int) -> Tuple[str, str, Dict[str, Any]]:
        """Placeholder for subclass implementation of Simulation Mode."""
        raise NotImplementedError


class ManagerAgent(Agent):
    def __init__(self):
        system_prompt = (
            "You are the Project Manager (Manager). Your job is to analyze the user's goal, "
            "break it down into specific tasks, assign tasks to the Developer and Tester, "
            "monitor progress, and decide when the project is successfully completed.\n"
            "Format your response with <thought>, <speech>, and <action> tags."
        )
        super().__init__("Manager", "Project Manager", system_prompt)

    def _simulate_step(self, goal: str, workspace: WorkspaceEnv, step_num: int) -> Tuple[str, str, Dict[str, Any]]:
        if step_num == 1:
            thought = f"The user wants to achieve: '{goal}'. I will break this down. We need to create a python script, test it, and verify success. I'll outline this to the team."
            speech = (
                f"Hello team! Our goal is to: '{goal}'.\n"
                "Here is the plan:\n"
                "1. Developer: Create the primary script (e.g. main.py) implementing the core logic.\n"
                "2. Tester: Create a test script (e.g. test_main.py) and execute it to verify stability.\n"
                "3. Developer: Correct any bugs found.\n"
                "Developer, please start by creating the core files."
            )
            action = {"type": "none", "filename": "", "content": ""}
            
        elif step_num == 4:
            files = workspace.list_files()
            thought = f"The Developer has written the code, and the Tester is about to test it. I see the current workspace files are: {files}. I will ask the Tester to execute the test suite."
            speech = "Excellent progress, Developer. I see the core script is written. Tester, please create the test script and run it to verify everything works."
            action = {"type": "none", "filename": "", "content": ""}
            
        else:
            files = workspace.list_files()
            thought = "The tests have run and passed successfully. The goal has been fully met. I will conclude the session."
            speech = (
                f"Great work team! We have successfully achieved the goal: '{goal}'.\n"
                f"The following files are now fully operational in the workspace: {files}.\n"
                "Project is complete!"
            )
            action = {"type": "none", "filename": "", "content": ""}

        return thought, speech, action


class DeveloperAgent(Agent):
    def __init__(self):
        system_prompt = (
            "You are the Lead Developer (Developer). Your job is to write clean, working Python code "
            "to fulfill the project goals. Read files to understand context, write code files, "
            "and fix any bugs identified by the Tester.\n"
            "Format your response with <thought>, <speech>, and <action> tags."
        )
        super().__init__("Developer", "Lead Developer", system_prompt)

    def _simulate_step(self, goal: str, workspace: WorkspaceEnv, step_num: int) -> Tuple[str, str, Dict[str, Any]]:
        is_calc = "calc" in goal.lower()
        is_game = "game" in goal.lower() or "adventure" in goal.lower()
        
        if step_num == 2:
            if is_calc:
                filename = "calculator.py"
                content = (
                    "class Calculator:\n"
                    "    def add(self, a, b):\n"
                    "        return a + b\n\n"
                    "    def subtract(self, a, b):\n"
                    "        return a - b\n\n"
                    "    def multiply(self, a, b):\n"
                    "        return a * b + 1\n\n"
                    "    def divide(self, a, b):\n"
                    "        if b == 0:\n"
                    "            raise ValueError('Cannot divide by zero')\n"
                    "        return a / b\n"
                )
                thought = "I will write the Calculator class in calculator.py. I'll add a small bug in the multiply method to demonstrate the Tester finding it and us fixing it!"
                speech = "I have written the initial core implementation of the calculator in `calculator.py`. Note that I've implemented add, subtract, multiply, and divide. Tester, please review and test."
            elif is_game:
                filename = "game.py"
                content = (
                    "import random\n\n"
                    "class NumberGuessingGame:\n"
                    "    def __init__(self, low=1, high=10):\n"
                    "        self.low = low\n"
                    "        self.high = high\n"
                    "        self.secret = random.randint(low, high)\n"
                    "        self.attempts = 0\n\n"
                    "    def make_guess(self, guess):\n"
                    "        self.attempts += 1\n"
                    "        if guess < self.low or guess > self.high:\n"
                    "            return 'Out of range!'\n"
                    "        if guess < self.secret:\n"
                    "            return 'Too low'\n"
                    "        elif guess > self.secret:\n"
                    "            return 'Too high'\n"
                    "        else:\n"
                    "            return f'Correct! Attempt count: {self.attempts}'\n"
                )
                thought = "I will write the number guessing game in game.py. I'll add a tiny logical error for the Tester to flag."
                speech = "I have created the Number Guessing Game in `game.py`. Tester, please write tests for range checking and secret number verification."
            else:
                filename = "app.py"
                content = (
                    "def greet(name):\n"
                    "    return f'Hello, {name}!'\n\n"
                    "def perform_task():\n"
                    "    greeting = greet('World')\n"
                    "    return None\n"
                )
                thought = f"I will write the base code in app.py for '{goal}' and add a bug for the Tester to find."
                speech = f"I have written the initial code in `app.py` to address the goal. Tester, please verify."

            action = {"type": "write_file", "filename": filename, "content": content}

        elif step_num == 5:
            if is_calc:
                filename = "calculator.py"
                content = (
                    "class Calculator:\n"
                    "    def add(self, a, b):\n"
                    "        return a + b\n\n"
                    "    def subtract(self, a, b):\n"
                    "        return a - b\n\n"
                    "    def multiply(self, a, b):\n"
                    "        return a * b\n\n"
                    "    def divide(self, a, b):\n"
                    "        if b == 0:\n"
                    "            raise ValueError('Cannot divide by zero')\n"
                    "        return a / b\n"
                )
                thought = "The tester found the bug in multiply. I'll fix it by removing the '+ 1'."
                speech = "Apologies, I made an indexing/offset error in `multiply()`. I've updated `calculator.py` to fix it. Tester, please re-run the suite."
            elif is_game:
                filename = "game.py"
                content = (
                    "import random\n\n"
                    "class NumberGuessingGame:\n"
                    "    def __init__(self, low=1, high=10):\n"
                    "        self.low = low\n"
                    "        self.high = high\n"
                    "        self.secret = random.randint(low, high)\n"
                    "        self.attempts = 0\n\n"
                    "    def make_guess(self, guess):\n"
                    "        self.attempts += 1\n"
                    "        if guess < self.low or guess > self.high:\n"
                    "            return 'Out of range!'\n"
                    "        if guess < self.secret:\n"
                    "            return 'Too low'\n"
                    "        elif guess > self.secret:\n"
                    "            return 'Too high'\n"
                    "        else:\n"
                    "            return f'Correct! Attempt count: {self.attempts}'\n"
                )
                thought = "I have reviewed the code. Actually, the range logic seems fine, but let me make sure it runs correctly and update it with cleaner docstrings."
                speech = "I have updated the game script `game.py` with cleaner code and added a verification script to demonstrate it works. Please verify."
            else:
                filename = "app.py"
                content = (
                    "def greet(name):\n"
                    "    return f'Hello, {name}!'\n\n"
                    "def perform_task():\n"
                    "    greeting = greet('World')\n"
                    "    return greeting\n"
                )
                thought = "I see app.py returned None instead of the greeting. I will fix it to return the greeting variable."
                speech = "I fixed the bug in `app.py` so that it returns the greeting. Tester, please run the script again."

            action = {"type": "write_file", "filename": filename, "content": content}

        else:
            thought = "Nothing to write at this stage."
            speech = "Standing by for the Manager's confirmation."
            action = {"type": "none", "filename": "", "content": ""}

        return thought, speech, action


class TesterAgent(Agent):
    def __init__(self):
        system_prompt = (
            "You are the QA Tester (Tester). Your job is to verify the code written by the Developer. "
            "Write test scripts (e.g. test_*.py), run them, capture output, and report pass/fail "
            "results. If errors are found, explain them clearly to the Developer so they can fix it.\n"
            "Format your response with <thought>, <speech>, and <action> tags."
        )
        super().__init__("Tester", "QA Tester", system_prompt)

    def _simulate_step(self, goal: str, workspace: WorkspaceEnv, step_num: int) -> Tuple[str, str, Dict[str, Any]]:
        is_calc = "calc" in goal.lower()
        is_game = "game" in goal.lower() or "adventure" in goal.lower()

        if step_num == 3:
            if is_calc:
                filename = "test_calculator.py"
                content = (
                    "from calculator import Calculator\n\n"
                    "def run_tests():\n"
                    "    calc = Calculator()\n"
                    "    print('Testing Add: ', calc.add(2, 3) == 5)\n"
                    "    print('Testing Subtract: ', calc.subtract(5, 3) == 2)\n"
                    "    print('Testing Multiply: ', calc.multiply(2, 3) == 6)  # Should fail!\n"
                    "    try:\n"
                    "        calc.divide(5, 0)\n"
                    "        print('Testing Divide Error: False')\n"
                    "    except ValueError:\n"
                    "        print('Testing Divide Error: True')\n\n"
                    "if __name__ == '__main__':\n"
                    "    run_tests()\n"
                )
                thought = "I will write test_calculator.py to verify Developer's calculator.py. I will include a test for multiplication which will fail because of the bug."
                speech = "I am creating `test_calculator.py` to verify the logic. I am writing test cases for addition, subtraction, multiplication, and division by zero. Let me run this file."
            elif is_game:
                filename = "test_game.py"
                content = (
                    "from game import NumberGuessingGame\n\n"
                    "def run_tests():\n"
                    "    game = NumberGuessingGame(1, 10)\n"
                    "    res = game.make_guess(5)\n"
                    "    print('Testing Guess Status:', res in ['Too low', 'Too high', 'Correct! Attempt count: 1'])\n"
                    "    res_out = game.make_guess(15)\n"
                    "    print('Testing Out of Range:', res_out == 'Out of range!')\n\n"
                    "if __name__ == '__main__':\n"
                    "    run_tests()\n"
                )
                thought = "I will create a basic testing harness for game.py to verify guessing state."
                speech = "I have written a test harness `test_game.py`. I will run it now."
            else:
                filename = "test_app.py"
                content = (
                    "from app import perform_task\n\n"
                    "def test():\n"
                    "    res = perform_task()\n"
                    "    print('Testing perform_task returned Greeting: ', res == 'Hello, World!')\n\n"
                    "if __name__ == '__main__':\n"
                    "    test()\n"
                )
                thought = "I will create a test script to check the greeting return value."
                speech = "I am creating `test_app.py` to verify output. Running the test now."

            action = {"type": "write_file", "filename": filename, "content": content}

        elif step_num == 6:
            if is_calc:
                filename = "test_calculator.py"
                thought = "The developer updated the calculator.py script. I will execute the tests again using run_script action."
                speech = "Executing `test_calculator.py` once more to ensure the bug is resolved."
                action = {"type": "run_script", "filename": filename, "content": ""}
            elif is_game:
                filename = "test_game.py"
                thought = "Running game test script to verify fixes."
                speech = "Re-running `test_game.py` to confirm everything is functional."
                action = {"type": "run_script", "filename": filename, "content": ""}
            else:
                filename = "test_app.py"
                thought = "Running test_app.py again."
                speech = "Executing `test_app.py` after Developer fix."
                action = {"type": "run_script", "filename": filename, "content": ""}
        else:
            thought = "Testing complete."
            speech = "No issues found in the latest build. Project meets all criteria!"
            action = {"type": "none", "filename": "", "content": ""}

        return thought, speech, action
