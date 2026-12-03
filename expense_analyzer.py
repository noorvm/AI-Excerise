
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found!")

client = genai.Client(api_key=api_key)

system_instruction = """
You are an expense analyzer.
Extract the amount, category and description.
Return the result in the requested JSON format.
"""

while True:
    expense = input("\nEnter your expense (or exit): ")

    if expense.lower().strip() == "exit":
        break

    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=expense,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema={
                "type":"OBJECT",
                "properties":{
                    "amount":{"type": "NUMBER"},
                    "category": {"type": "STRING"},
                    "description": {"type": "STRING"}
                },
                "required": ["amount", "category", "description"]
            }
        )
    )

    print("\nGemini Analysis:")
    print(response.text)

client.close()
