import os
import httpx
import gradio as gr
from dotenv import load_dotenv
from google import genai
from google.genai import types
from prompts import PROMPTS

original_client_init = httpx.Client.__init__

def patched_client_init(self, *args, **kwargs):
    kwargs['verify'] = False
    original_client_init(self, *args, **kwargs)

httpx.Client.__init__ = patched_client_init
class CLIAgent:
    def __init__(self):
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in the .env file")
        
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


agent = CLIAgent()

def process_request(user_input):
    if not user_input.strip():
        return "❌ Please enter a request"
    
    command = agent.natural_to_cli(user_input)
    return command

with gr.Blocks(title="CLI Agent - Translator") as demo:
    gr.Markdown("# 🎯 CLI Agent - Natural Language to Commands")
    gr.Markdown("The system translates natural language into Windows CLI commands")
    
    with gr.Row():
        with gr.Column():
            user_input = gr.Textbox(
                label="What would you like to do?",
                placeholder="For example: show me my IP address",
                lines=2
            )
            submit_btn = gr.Button("🚀 Translate to Command", variant="primary")
        
        with gr.Column():
            command_output = gr.Textbox(label="Generated CLI Command", interactive=False, lines=2)
    
    submit_btn.click(
        fn=process_request,
        inputs=[user_input],
        outputs=[command_output]
    )
    
    gr.Examples(
        examples=[
            ["show my IP address"],
            ["show me all files in the folder"],
            ["delete all temporary files in the downloads folder"],
        ],
        inputs=user_input
    )

if __name__ == "__main__":
    demo.launch()