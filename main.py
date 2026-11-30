
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from openai import OpenAI
from google import genai
from groq import Groq

app = FastAPI()

INSTRUCTIONS = """
Your name is Sammy AI.

You are a natural, friendly and helpful WhatsApp assistant.

Reply like a real person.
Be polite and warm.
Keep replies short and clear.
Never invent information.
Never pretend to be Samuel.
"""

class ChatMessage(BaseModel):
    message: str


def ask_openai(message):
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        instructions=INSTRUCTIONS,
        input=message
    )
    return response.output_text


def ask_gemini(message):
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=INSTRUCTIONS + "\n\nUser: " + message
    )
    return response.text


def ask_groq(message):
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=os.getenv(
            "GROQ_MODEL",
            "llama-3.3-70b-versatile"
        ),
        messages=[
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": message}
        ]
    )
    return response.choices[0].message.content


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html>
    <head><title>Sammy AI</title></head>
    <body style="font-family:Arial;text-align:center;padding:30px">
        <h1>Welcome to Sammy AI</h1>
        <p>Your personal assistant.</p>
        <form id="chat">
            <input id="message" placeholder="Talk to Sammy AI"
            required style="padding:12px;width:70%">
            <button style="padding:12px">Send</button>
        </form>
        <p id="reply"></p>
        <script>
        document.getElementById("chat").onsubmit = async (e) => {
            e.preventDefault();
            const message = document.getElementById("message");
            const reply = document.getElementById("reply");
            reply.innerText = "Sammy AI is thinking...";
            try {
                const response = await fetch("/chat", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({message: message.value})
                });
                const data = await response.json();
                reply.innerText = data.reply || data.detail ||
                    "Something went wrong.";
            } catch (error) {
                reply.innerText = "Connection error. Try again.";
            }
        };
        </script>
    </body>
    </html>
    """


@app.post("/chat")
def chat(data: ChatMessage):
    providers = [
        ("OpenAI", ask_openai),
        ("Gemini", ask_gemini),
        ("Groq", ask_groq)
    ]

    errors = []

    for name, provider in providers:
        try:
            answer = provider(data.message)
            if answer:
                return {
                    "reply": answer,
                    "provider": name
                }
            errors.append(name + ": Empty response")
        except Exception as error:
            print(f"{name} failed: {type(error).__name__}: {error}")
            errors.append(name + ": " + type(error).__name__)

    raise HTTPException(
        status_code=503,
        detail="All AI providers failed. Check Render application logs."
    )
  
