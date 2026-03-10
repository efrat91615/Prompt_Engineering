import os
import subprocess
import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types
from prompts import PROMPTS

original_client = httpx.Client

def patched_client(*args, **kwargs):
    kwargs['verify'] = False
    return original_client(*args, **kwargs)

httpx.Client = patched_client

class CLIAgent:
    def __init__(self):
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env file")
        
        self.client = genai.Client(api_key=api_key)
        self.model_name = 'gemini-2.5-flash'
    
    def natural_to_cli(self, user_input: str) -> str:
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=user_input,
            config=types.GenerateContentConfig(
                system_instruction=PROMPTS["natural_language_system"],
                temperature=0.0
            )
        )
        return response.text.strip()
    
    def validate_command(self, command: str) -> tuple[bool, str]:
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=f"בדוק את הפקודה הבאה: {command}",
            config=types.GenerateContentConfig(
                system_instruction=PROMPTS["command_validator_system"],
                temperature=0.0
            )
        )
        result = response.text.strip().upper()
        is_safe = result.startswith("YES")
        return is_safe, result
    
    def execute_command(self, command: str) -> str:
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                timeout=30
            )
            
            raw_output = result.stdout if result.stdout else result.stderr
            return raw_output.decode('cp862', errors='replace').strip()
            
        except subprocess.TimeoutExpired:
            return "Command timeout - execution stopped."
        except Exception as e:
            return f"System error: {str(e)}"


def main():
    try:
        agent = CLIAgent()
    except ValueError as e:
        print(f"Error: {e}")
        return

    print("🎯 CLI Agent - Natural Language to Commands")
    print("Type 'exit' to quit\n")
    
    while True:
        user_input = input("📝 What would you like to do? ")
        
        if user_input.lower() in ['exit', 'quit']:
            print("Goodbye! 👋")
            break
        
        if not user_input.strip():
            continue
        
        print("\n🔄 Translating to CLI command...")
        command = agent.natural_to_cli(user_input)
        print(f"💻 Command: {command}")
        
        print("\n🔍 Checking safety...")
        is_safe, validation = agent.validate_command(command)
        
        if not is_safe:
            print(f"⚠️  Command marked as unsafe: {validation}")
            continue
            
        confirm = input("\n✅ Command is safe. Execute? (y/n): ")
        
        if confirm.lower() in ['y', 'yes']:
            print("\n⚡ Executing...\n")
            output = agent.execute_command(command)
            print("=== Output ===")
            print(output)
            print("==============\n")
        else:
            print("Execution cancelled.\n")


if __name__ == "__main__":
    main()