import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import json

# Pydantic models
class DialogueScript(BaseModel):
    script: List[tuple]  # [("A", "Hi"), ("B", "Hello")]
    user_role: str = "A"

class UserInput(BaseModel):
    session_id: str
    message: Optional[str] = None

class DialogueResponse(BaseModel):
    response: str
    current_index: int
    user_role: str

class DialogueManager:
    def __init__(self, script, user_role="A"):
        """
        script: list[tuple[str, str]]  ví dụ: [("A", "Hi"), ("B","Hello"), ...]
        user_role: "A" hoặc "B"
        """
        self.script = script
        self.user_role = user_role
        self.index = 0  # con trỏ câu kế tiếp sẽ được dò tìm từ đây

    @property
    def opponent_role(self):
        return "B" if self.user_role == "A" else "A"

    def switch_role(self):
        """Đổi vai TRONG KHI ĐANG CHƠI (không reset tiến độ)."""
        self.user_role = self.opponent_role

    def _find_next_by_role(self, role, start):
        for i in range(start, len(self.script)):
            if self.script[i][0] == role:
                return i
        return None

    def next(self, user_input=None):
        """
        Gọi mỗi khi người dùng gửi input.
        Quy ước: input của bạn tương ứng với câu kế tiếp của VAI BẠN trong script.
        Hàm sẽ trả về câu của VAI ĐỐI DIỆN ngay sau đó.
        """
        # 1) "Tiêu thụ" câu tiếp theo của vai người dùng
        i_user = self._find_next_by_role(self.user_role, self.index)
        if i_user is None:
            return "Hết hội thoại!"
        self.index = i_user + 1  # đã nói xong câu của bạn

        # 2) Trả lời bằng câu kế tiếp của vai đối diện
        i_opp = self._find_next_by_role(self.opponent_role, self.index)
        if i_opp is None:
            return "Hết hội thoại!"
        speaker, text = self.script[i_opp]
        self.index = i_opp + 1
        return f"{speaker}: {text}"

# Database setup
def init_db():
    conn = sqlite3.connect("dialogue.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dialogue_sessions (
            session_id TEXT PRIMARY KEY,
            script TEXT NOT NULL,
            user_role TEXT NOT NULL,
            current_index INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scenarios (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            script TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Insert default scenarios if table is empty
    cursor.execute("SELECT COUNT(*) FROM scenarios")
    if cursor.fetchone()[0] == 0:
        scenarios = [
            {
                'id': 'greeting',
                'title': '👋 Basic Greeting',
                'description': 'Practice basic greetings and self-introduction',
                'script': [
                    ['A', 'Hello! My name is John.'],
                    ['B', 'Hi John! I\'m Sarah. Nice to meet you.'],
                    ['A', 'Nice to meet you too. What do you do for work?'],
                    ['B', 'I\'m a teacher. How about you?'],
                    ['A', 'I\'m a software engineer.'],
                    ['B', 'That sounds interesting! Do you enjoy your job?'],
                    ['A', 'Yes, I love it. How about teaching?'],
                    ['B', 'It\'s great! I enjoy working with students.']
                ]
            },
            {
                'id': 'restaurant',
                'title': '🍽️ Restaurant Ordering',
                'description': 'Practice dialogue between customer and waiter',
                'script': [
                    ['A', 'Good evening! Do you have a table available?'],
                    ['B', 'Good evening! Yes, we do. How many people?'],
                    ['A', 'Just two people, please.'],
                    ['B', 'Perfect! Please follow me to this table. Here\'s the menu.'],
                    ['A', 'Thank you. What\'s today\'s special?'],
                    ['B', 'Today we have grilled salmon and beef steak. Both are excellent.'],
                    ['A', 'I\'ll have the grilled salmon. What about drinks?'],
                    ['B', 'What would you like to drink? We have soda, juice, tea...'],
                    ['A', 'I\'ll have iced tea, please.'],
                    ['B', 'Perfect! Your order will be ready in 15 minutes.']
                ]
            },
            {
                'id': 'shopping',
                'title': '🛍️ Clothes Shopping',
                'description': 'Shopping dialogue at a clothing store',
                'script': [
                    ['A', 'Excuse me, I\'m looking for a dress shirt.'],
                    ['B', 'Of course! What style are you looking for?'],
                    ['A', 'I need a white one, long sleeves.'],
                    ['B', 'What size do you wear?'],
                    ['A', 'Medium. Can I try it on?'],
                    ['B', 'Certainly! The fitting room is over there.'],
                    ['A', 'This fits perfectly. How much is it?'],
                    ['B', 'It\'s $45. We have a 10% discount today.'],
                    ['A', 'So that\'s $40.50, right?'],
                    ['B', 'Exactly! Would you like anything else?']
                ]
            },
            {
                'id': 'doctor',
                'title': '👩‍⚕️ Doctor Visit',
                'description': 'Conversation between patient and doctor',
                'script': [
                    ['A', 'Hello doctor. I\'ve been having headaches for several days.'],
                    ['B', 'Hello. When did the headaches start?'],
                    ['A', 'They started last Monday, about 5 days ago.'],
                    ['B', 'Are they constant or occasional?'],
                    ['A', 'Mainly in the evenings and when I stay up late.'],
                    ['B', 'Have you been feeling stressed lately?'],
                    ['A', 'Yes, I\'ve been working a lot and not getting enough sleep.'],
                    ['B', 'It sounds like it might be from fatigue. I\'ll prescribe some medication.'],
                    ['A', 'Thank you, doctor. How should I take the medicine?'],
                    ['B', 'Take two pills daily after meals, and make sure you get enough rest.']
                ]
            },
            {
                'id': 'job_interview',
                'title': '💼 Job Interview',
                'description': 'Practice job interview conversation',
                'script': [
                    ['A', 'Good morning. I\'m here for the marketing position interview.'],
                    ['B', 'Good morning! Please have a seat. Tell me about yourself.'],
                    ['A', 'I have 3 years of experience in digital marketing and social media.'],
                    ['B', 'That\'s great. What interests you about this position?'],
                    ['A', 'I love creating campaigns that connect with customers.'],
                    ['B', 'What would you say is your greatest strength?'],
                    ['A', 'I\'m very creative and good at analyzing data.'],
                    ['B', 'Do you have any questions about the company?'],
                    ['A', 'What are the opportunities for professional growth here?'],
                    ['B', 'We offer training programs and promotion opportunities. When can you start?']
                ]
            },
            {
                'id': 'hotel_checkin',
                'title': '🏨 Hotel Check-in',
                'description': 'Hotel reception conversation',
                'script': [
                    ['A', 'Good afternoon. I have a reservation under the name Smith.'],
                    ['B', 'Good afternoon, Mr. Smith. Let me check... Yes, here it is. Two nights?'],
                    ['A', 'That\'s correct. Is the room ready?'],
                    ['B', 'Yes, your room is ready. It\'s on the 5th floor. Here\'s your key card.'],
                    ['A', 'Thank you. What time is breakfast served?'],
                    ['B', 'Breakfast is from 6:30 to 10:30 AM in the restaurant.'],
                    ['A', 'Is there WiFi in the room?'],
                    ['B', 'Yes, the password is "welcome2024". Is there anything else I can help you with?'],
                    ['A', 'Could you recommend a good restaurant nearby?'],
                    ['B', 'Certainly! There\'s an excellent Italian restaurant just two blocks away.']
                ]
            }
        ]
        
        for scenario in scenarios:
            cursor.execute("""
                INSERT INTO scenarios (id, title, description, script)
                VALUES (?, ?, ?, ?)
            """, (scenario['id'], scenario['title'], scenario['description'], json.dumps(scenario['script'])))
    
    conn.commit()
    conn.close()

def save_session(session_id: str, manager: DialogueManager):
    conn = sqlite3.connect("dialogue.db")
    cursor = conn.cursor()
    
    script_json = json.dumps(manager.script)
    cursor.execute("""
        INSERT OR REPLACE INTO dialogue_sessions 
        (session_id, script, user_role, current_index)
        VALUES (?, ?, ?, ?)
    """, (session_id, script_json, manager.user_role, manager.index))
    
    conn.commit()
    conn.close()

def load_session(session_id: str) -> Optional[DialogueManager]:
    conn = sqlite3.connect("dialogue.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT script, user_role, current_index 
        FROM dialogue_sessions 
        WHERE session_id = ?
    """, (session_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    script = json.loads(row[0])
    manager = DialogueManager(script, row[1])
    manager.index = row[2]
    return manager

def get_all_scenarios():
    conn = sqlite3.connect("dialogue.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, title, description, script FROM scenarios ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    
    scenarios = []
    for row in rows:
        scenarios.append({
            'id': row[0],
            'title': row[1],
            'description': row[2],
            'script': json.loads(row[3])
        })
    
    return scenarios

def get_scenario_by_id(scenario_id: str):
    conn = sqlite3.connect("dialogue.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, title, description, script FROM scenarios WHERE id = ?", (scenario_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
        
    return {
        'id': row[0],
        'title': row[1],
        'description': row[2],
        'script': json.loads(row[3])
    }

# FastAPI app
app = FastAPI(title="Dialogue Manager API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cho phép tất cả origins
    allow_credentials=True,
    allow_methods=["*"],  # Cho phép tất cả HTTP methods
    allow_headers=["*"],  # Cho phép tất cả headers
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/scenarios")
async def get_scenarios():
    """Lấy danh sách tất cả kịch bản"""
    try:
        scenarios = get_all_scenarios()
        return {"scenarios": scenarios}
    except Exception as e:
        raise HTTPException(500, f"Error getting scenarios: {str(e)}")

@app.get("/scenarios/{scenario_id}")
async def get_scenario(scenario_id: str):
    """Lấy thông tin chi tiết một kịch bản"""
    scenario = get_scenario_by_id(scenario_id)
    if not scenario:
        raise HTTPException(404, "Scenario not found")
    return scenario

@app.post("/dialogue/create-from-scenario")
async def create_dialogue_from_scenario(scenario_id: str, user_role: str = "A"):
    """Tạo session hội thoại từ kịch bản có sẵn"""
    scenario = get_scenario_by_id(scenario_id)
    if not scenario:
        raise HTTPException(404, "Scenario not found")
    
    try:
        manager = DialogueManager(scenario['script'], user_role)
        
        # Generate session ID
        import uuid
        session_id = str(uuid.uuid4())
        
        save_session(session_id, manager)
        
        return {
            "session_id": session_id,
            "scenario_title": scenario['title'],
            "user_role": user_role,
            "opponent_role": manager.opponent_role,
            "total_lines": len(scenario['script'])
        }
    except Exception as e:
        raise HTTPException(500, f"Error creating session from scenario: {str(e)}")

@app.post("/dialogue/create", response_model=dict)
async def create_dialogue_session(data: DialogueScript):
    """Tạo session hội thoại mới"""
    try:
        # Validate script format
        for item in data.script:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise HTTPException(400, "Script format invalid. Expected list of [speaker, text]")
        
        manager = DialogueManager(data.script, data.user_role)
        
        # Generate session ID
        import uuid
        session_id = str(uuid.uuid4())
        
        save_session(session_id, manager)
        
        return {
            "session_id": session_id,
            "user_role": data.user_role,
            "opponent_role": manager.opponent_role,
            "total_lines": len(data.script)
        }
    except Exception as e:
        raise HTTPException(500, f"Error creating session: {str(e)}")

@app.post("/dialogue/next", response_model=DialogueResponse)
async def next_dialogue(data: UserInput):
    """Gửi input và nhận response tiếp theo"""
    manager = load_session(data.session_id)
    if not manager:
        raise HTTPException(404, "Session not found")
    
    try:
        response = manager.next(data.message)
        save_session(data.session_id, manager)
        
        return DialogueResponse(
            response=response,
            current_index=manager.index,
            user_role=manager.user_role
        )
    except Exception as e:
        raise HTTPException(500, f"Error processing dialogue: {str(e)}")

@app.post("/dialogue/switch-role")
async def switch_role(data: UserInput):
    """Đổi vai trong session"""
    manager = load_session(data.session_id)
    if not manager:
        raise HTTPException(404, "Session not found")
    
    old_role = manager.user_role
    manager.switch_role()
    save_session(data.session_id, manager)
    
    return {
        "old_role": old_role,
        "new_role": manager.user_role,
        "current_index": manager.index
    }

@app.get("/dialogue/status/{session_id}")
async def get_dialogue_status(session_id: str):
    """Lấy thông tin trạng thái session"""
    manager = load_session(session_id)
    if not manager:
        raise HTTPException(404, "Session not found")
    
    return {
        "session_id": session_id,
        "user_role": manager.user_role,
        "opponent_role": manager.opponent_role,
        "current_index": manager.index,
        "total_lines": len(manager.script),
        "remaining_lines": len(manager.script) - manager.index
    }

@app.delete("/dialogue/{session_id}")
async def delete_dialogue_session(session_id: str):
    """Xóa session hội thoại"""
    manager = load_session(session_id)
    if not manager:
        raise HTTPException(404, "Session not found")
    
    delete_session(session_id)
    return {"message": "Session deleted successfully"}

@app.get("/")
async def root():
    return {"message": "Dialogue Manager API is running"}

# Example usage
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

# Cách sử dụng:
# 1. Chạy server: python main.py
# 2. Tạo session: POST /dialogue/create với body:
#    {
#      "script": [["A", "Chào bạn"], ["B", "Xin chào"], ["A", "Bạn khỏe không?"], ["B", "Tôi khỏe, cảm ơn"]],
#      "user_role": "A"
#    }
# 3. Gửi tin nhắn: POST /dialogue/next với body:
#    {
#      "session_id": "uuid-từ-bước-2",
#      "message": "Tin nhắn của bạn"
#    }