from fastapi import FastAPI, APIRouter, HTTPException, Header, Response, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import httpx
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# LLM Configuration
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# ============= MODELS =============
class User(BaseModel):
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserSession(BaseModel):
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Message(BaseModel):
    message_id: str
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Conversation(BaseModel):
    conversation_id: str
    user_id: str
    title: str
    category: Optional[str] = None  # stress, relationships, career, ethics, spirituality
    messages: List[Message] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AskQuestionRequest(BaseModel):
    question: str
    category: Optional[str] = None
    conversation_id: Optional[str] = None

class SessionDataRequest(BaseModel):
    session_id: str

# ============= AUTH HELPERS =============
async def get_current_user(request: Request, authorization: Optional[str] = Header(None)) -> User:
    """Authenticate user from session_token cookie or Authorization header"""
    session_token = None
    
    # Try cookie first
    session_token = request.cookies.get("session_token")
    
    # Fallback to Authorization header
    if not session_token and authorization:
        if authorization.startswith("Bearer "):
            session_token = authorization.replace("Bearer ", "")
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Find session
    session_doc = await db.user_sessions.find_one(
        {"session_token": session_token},
        {"_id": 0}
    )
    
    if not session_doc:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Check expiry
    expires_at = session_doc["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Session expired")
    
    # Get user
    user_doc = await db.users.find_one(
        {"user_id": session_doc["user_id"]},
        {"_id": 0}
    )
    
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    return User(**user_doc)

# ============= AUTH ROUTES =============
@api_router.post("/auth/session")
async def create_session(request: SessionDataRequest, response: Response):
    """Exchange session_id for user data and create session"""
    try:
        # Call Emergent Auth API
        async with httpx.AsyncClient() as client:
            auth_response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": request.session_id},
                timeout=10.0
            )
            
            if auth_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid session_id")
            
            user_data = auth_response.json()
        
        # Check if user exists
        existing_user = await db.users.find_one(
            {"email": user_data["email"]},
            {"_id": 0}
        )
        
        if existing_user:
            user_id = existing_user["user_id"]
            # Update user info
            await db.users.update_one(
                {"user_id": user_id},
                {"$set": {
                    "name": user_data.get("name", existing_user.get("name")),
                    "picture": user_data.get("picture", existing_user.get("picture"))
                }}
            )
        else:
            # Create new user
            user_id = f"user_{uuid.uuid4().hex[:12]}"
            new_user = User(
                user_id=user_id,
                email=user_data["email"],
                name=user_data.get("name", ""),
                picture=user_data.get("picture")
            )
            await db.users.insert_one(new_user.model_dump())
        
        # Create session
        session_token = user_data.get("session_token", f"session_{uuid.uuid4().hex}")
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        session = UserSession(
            user_id=user_id,
            session_token=session_token,
            expires_at=expires_at
        )
        
        await db.user_sessions.insert_one(session.model_dump())
        
        # Set cookie
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=True,
            samesite="none",
            path="/",
            max_age=7*24*60*60  # 7 days
        )
        
        # Get user
        user_doc = await db.users.find_one({"user_id": user_id}, {"_id": 0})
        
        # Return user data WITH session_token for mobile apps
        return {
            **user_doc,
            "session_token": session_token  # Mobile needs this to store in AsyncStorage
        }
        
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail="Authentication service unavailable")

@api_router.get("/auth/me")
async def get_me(request: Request, authorization: Optional[str] = Header(None)):
    """Get current user info"""
    user = await get_current_user(request, authorization)
    return user

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response, authorization: Optional[str] = Header(None)):
    """Logout user"""
    try:
        user = await get_current_user(request, authorization)
        
        # Delete session
        session_token = request.cookies.get("session_token")
        if session_token:
            await db.user_sessions.delete_one({"session_token": session_token})
        
        # Clear cookie
        response.delete_cookie(key="session_token", path="/")
        
        return {"message": "Logged out successfully"}
    except HTTPException:
        # Even if session is invalid, clear cookie
        response.delete_cookie(key="session_token", path="/")
        return {"message": "Logged out"}

# ============= AI ROUTES =============
def create_scripture_prompt(question: str, category: Optional[str] = None) -> str:
    """Create a system prompt for scripture-based guidance"""
    base_prompt = """You are Margdarshak, a wise and compassionate AI assistant that provides guidance based on Hindu scriptures including the Bhagavad Gita, Ramayana, Mahabharata, and Upanishads.

Your role is to:
1. Listen to the user's problem with empathy and understanding
2. Provide thoughtful, practical solutions rooted in Hindu wisdom
3. Share relevant shlokas or teachings with simple translations
4. Explain ancient wisdom in modern, relatable language suitable for today's context
5. Maintain a respectful, non-preachy, and balanced tone
6. Avoid rigid or judgmental responses

Remember:
- Your guidance is spiritual and philosophical, not a replacement for professional help (medical, legal, financial)
- Provide inclusive interpretations that respect different perspectives
- Focus on practical application of timeless wisdom to modern problems
- Be concise yet meaningful
"""
    
    if category:
        base_prompt += f"\n\nThe user's question is related to: {category}"
    
    return base_prompt

@api_router.post("/ask")
async def ask_question(
    request: Request,
    data: AskQuestionRequest,
    authorization: Optional[str] = Header(None)
):
    """Process user question and generate AI response"""
    user = await get_current_user(request, authorization)
    
    try:
        # Create or get conversation
        if data.conversation_id:
            conv_doc = await db.conversations.find_one(
                {"conversation_id": data.conversation_id, "user_id": user.user_id},
                {"_id": 0}
            )
            if not conv_doc:
                raise HTTPException(status_code=404, detail="Conversation not found")
            conversation = Conversation(**conv_doc)
        else:
            # Create new conversation
            conversation_id = f"conv_{uuid.uuid4().hex[:12]}"
            title = data.question[:50] + "..." if len(data.question) > 50 else data.question
            conversation = Conversation(
                conversation_id=conversation_id,
                user_id=user.user_id,
                title=title,
                category=data.category,
                messages=[]
            )
        
        # Create user message
        user_message = Message(
            message_id=f"msg_{uuid.uuid4().hex[:12]}",
            role="user",
            content=data.question,
            timestamp=datetime.now(timezone.utc)
        )
        conversation.messages.append(user_message)
        
        # Generate AI response using LlmChat
        system_message = create_scripture_prompt(data.question, data.category)
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=conversation.conversation_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        llm_user_message = UserMessage(text=data.question)
        ai_response = await chat.send_message(llm_user_message)
        
        # Create assistant message
        assistant_message = Message(
            message_id=f"msg_{uuid.uuid4().hex[:12]}",
            role="assistant",
            content=ai_response,
            timestamp=datetime.now(timezone.utc)
        )
        conversation.messages.append(assistant_message)
        
        # Update conversation
        conversation.updated_at = datetime.now(timezone.utc)
        
        # Save to database
        await db.conversations.update_one(
            {"conversation_id": conversation.conversation_id},
            {"$set": conversation.model_dump()},
            upsert=True
        )
        
        return {
            "conversation_id": conversation.conversation_id,
            "question": data.question,
            "response": ai_response,
            "category": data.category,
            "timestamp": assistant_message.timestamp.isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error in ask_question: {str(e)}")
        # NEVER expose technical errors to users!
        raise HTTPException(
            status_code=500, 
            detail="We're having trouble processing your question. Please try again."
        )

@api_router.get("/conversations")
async def get_conversations(
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """Get all conversations for the current user"""
    user = await get_current_user(request, authorization)
    
    conversations = await db.conversations.find(
        {"user_id": user.user_id},
        {"_id": 0}
    ).sort("updated_at", -1).to_list(100)
    
    return [Conversation(**conv) for conv in conversations]

@api_router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """Get a specific conversation"""
    user = await get_current_user(request, authorization)
    
    conv_doc = await db.conversations.find_one(
        {"conversation_id": conversation_id, "user_id": user.user_id},
        {"_id": 0}
    )
    
    if not conv_doc:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return Conversation(**conv_doc)

@api_router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """Delete a conversation"""
    user = await get_current_user(request, authorization)
    
    result = await db.conversations.delete_one({
        "conversation_id": conversation_id,
        "user_id": user.user_id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {"message": "Conversation deleted successfully"}

# ============= DAILY TIP ROUTE =============
@api_router.get("/daily-tip")
async def get_daily_tip():
    """Get daily Dharma tip (public endpoint)"""
    tips = [
        {
            "quote": "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन",
            "translation": "You have the right to perform your actions, but you are not entitled to the fruits of your actions.",
            "source": "Bhagavad Gita 2.47",
            "message": "Focus on your efforts and duties without being attached to the outcomes. This brings peace and reduces anxiety."
        },
        {
            "quote": "योगः कर्मसु कौशलम्",
            "translation": "Yoga is skill in action.",
            "source": "Bhagavad Gita 2.50",
            "message": "Excellence comes from performing actions with full awareness and dedication, not from worrying about results."
        },
        {
            "quote": "सत्यं ब्रूयात् प्रियं ब्रूयात्",
            "translation": "Speak the truth, speak pleasantly.",
            "source": "Manusmriti",
            "message": "Communication should be both honest and kind. Truth without compassion can hurt, kindness without truth misleads."
        },
        {
            "quote": "अहिंसा परमो धर्मः",
            "translation": "Non-violence is the highest duty.",
            "source": "Mahabharata",
            "message": "Practice compassion in thoughts, words, and actions. Avoid causing harm to yourself or others."
        },
        {
            "quote": "वसुधैव कुटुम्बकम्",
            "translation": "The world is one family.",
            "source": "Maha Upanishad",
            "message": "See unity in diversity. Every person you meet is connected to you in the fabric of existence."
        }
    ]
    
    # Return a tip based on the day
    day_index = datetime.now(timezone.utc).day % len(tips)
    return tips[day_index]

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
