import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

print(f"GROQ_API_KEY   : {'set' if GROQ_API_KEY else 'NOT SET'}")
print(f"GOOGLE_API_KEY : {'set' if GOOGLE_API_KEY else 'NOT SET'}")
print(f"OPENAI_API_KEY : {'set' if OPENAI_API_KEY else 'NOT SET'}")


def main():
    print("Hello from trip-planner!")


if __name__ == "__main__":
    main()
