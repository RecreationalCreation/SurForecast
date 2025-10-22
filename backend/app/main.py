import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

app = FastAPI(title="SurfForecast API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatAskRequest(BaseModel):
    text: str = Field(..., description="Pergunta do usuário (somente sobre surf)")
    lat: Optional[float] = None
    lon: Optional[float] = None
    date: Optional[str] = Field(None, description="YYYY-MM-DD")

class ChatAskResponse(BaseModel):
    answer: str
    used_location: Optional[dict] = None
    used_date: Optional[str] = None
    orientation: Optional[dict] = None
    best_windows: Optional[list] = None
    debug: Optional[dict] = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/chat/ask", response_model=ChatAskResponse)
async def chat_ask(body: ChatAskRequest):
    """
    MVP MOCK: responde com texto estático.
    Próximos passos:
    - extrair local/data
    - calcular orientação (OSM/Overpass)
    - consultar Stormglass
    - montar resposta com pontuação
    """
    if not body.text or len(body.text.strip()) == 0:
        raise HTTPException(status_code=400, detail="Texto da pergunta é obrigatório.")

    return ChatAskResponse(
        answer="Exemplo de resposta. Em breve, usaremos orientação real da praia e previsão para responder com precisão.",
        used_location=({"lat": body.lat, "lon": body.lon} if body.lat and body.lon else None),
        used_date=body.date,
        orientation=None,
        best_windows=[],
        debug={"note": "mock response"},
    )