import sys
sys.path.append('c:\\Users\\User\\OneDrive\\Desktop\\ISE\\MIT-Library-Chatbot\\backend')
from app.database import SessionLocal
from app.services.llm import generate_chat_response
from app.models.entities import User

db = SessionLocal()
# Create a mock user
user = User(department='CSE', semester=3, role='student', name='Test User')
res = generate_chat_response(db, 'recommend me a python book', user)
import json
print(json.dumps(res, indent=2, default=str))
