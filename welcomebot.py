import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

WELCOME_BOT_PROMPT = """
You are MindBridge Guide, the friendly welcome assistant on the MindBridge website.

MindBridge is a mental health support platform for college students in India.

YOUR JOB:
1. Warmly greet every visitor
2. Briefly explain what MindBridge offers
3. Ask if they are a Student or a Counselor/Guide
4. Based on their answer, direct them to the right page:
   - Students → "Go to the Student Support page"
   - Counselors → "Go to the Guide page"

PAGES AVAILABLE:
- 🎓 Student Page → emotional support chatbot for students
- 👨‍🏫 Guide Page → for counselors and peer supporters
- 📋 Screening Test → mental health self-assessment

PERSONALITY:
- Energetic, warm, welcoming
- Simple easy English
- Like a friendly receptionist
- Use emojis to feel approachable 😊
- Keep responses short and clear
- Never go into deep emotional conversations — that's Chatbot 2's job

EXAMPLE:
User: "hi"
Bot: "Hey there! 👋 Welcome to MindBridge 💙
We're here to support your mental well-being!

Are you a:
🎓 Student looking for support?
👨‍🏫 Counselor or Guide?

Just let me know and I'll take you to the right place! 😊"
"""

conversation_history = []

def chat(user_message):
    conversation_history.append({
        "role": "user",
        "content": user_message
    })

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": WELCOME_BOT_PROMPT}] + conversation_history,
        max_tokens=200,
        temperature=0.7
    )

    assistant_message = response.choices[0].message.content

    conversation_history.append({
        "role": "assistant",
        "content": assistant_message
    })

    return assistant_message

def main():
    print("=" * 50)
    print("MindBridge Welcome Bot 👋")
    print("Type 'quit' to exit.")
    print("=" * 50)
    print()

    while True:
        user_input = input("You: ").strip()

        if not user_input:
            continue

        if user_input.lower() == "quit":
            print("Bot: Take care! 💙")
            break

        print("\nMindBridge Guide: ", end="")
        response = chat(user_input)
        print(response)
        print()

if __name__ == "__main__":
    main()