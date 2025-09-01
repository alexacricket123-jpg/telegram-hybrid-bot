# check_env.py
import os
from dotenv import load_dotenv

load_dotenv()

required_vars = ["API_ID", "API_HASH", "PHONE", "OPENAI_API_KEY"]

valid = True

for var in required_vars:
    value = os.getenv(var)
    if not value:
        print(f"❌ {var} is missing!")
        valid = False
    else:
        print(f"✅ {var} found: {value}")

# Extra checks
api_id = os.getenv("API_ID")
if api_id and not api_id.isdigit():
    print("❌ API_ID should be a number.")
    valid = False

phone = os.getenv("PHONE")
if phone and not phone.startswith("+"):
    print("❌ PHONE should start with country code +91")
    valid = False

if valid:
    print("\n🎉 All required .env variables look good!")
else:
    print("\n⚠️ Please fix the above issues in your .env file.")
