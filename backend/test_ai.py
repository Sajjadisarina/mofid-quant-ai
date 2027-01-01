import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
client = OpenAI(base_url="https://api.gapgpt.app/v1", api_key=os.getenv("GAPGPT_API_KEY"))

names = sorted(m.id for m in client.models.list().data if "gemini" in m.id)
print("مدل‌ها:", names)

model = os.getenv("GAPGPT_MODEL") or next(n for n in names if "flash" in n)
print("مدل آزمایش:", model)

tools = [{
    "type": "function",
    "function": {
        "name": "get_risk",
        "description": "ریسک یک نماد بورس ایران",
        "parameters": {
            "type": "object",
            "properties": {"symbol": {"type": "string"}},
            "required": ["symbol"],
        },
    },
}]

answer = client.chat.completions.create(
    model=model,
    messages=[{"role": "user", "content": "ریسک فولاد چقدر است؟"}],
    tools=tools,
)
message = answer.choices[0].message
print("درخواست تابع:", message.tool_calls)
print("متن:", message.content)