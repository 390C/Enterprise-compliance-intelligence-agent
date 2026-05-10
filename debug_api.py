# debug_env.py
from dotenv import load_dotenv
import os

result = load_dotenv()
print("dotenv loaded:", result)
print("Key found:", os.getenv("FIREWORKS_API_KEY"))
print("Key length:", len(os.getenv("FIREWORKS_API_KEY") or ""))