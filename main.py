# main.py - il server del ping-pong e della stima del canone
import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
# 1. creiamo l'applicazione e rendiamo raggiungibile la cartella static
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
# 2. carichiamo il modello di regressione una sola volta, all'avvio del server
modello = joblib.load("modello_appartamenti.joblib")

# 3. i dati che il server riceve
class Colpo(BaseModel):
    parola: str

class Appartamento(BaseModel):
    # stessi nomi e stesso ordine delle colonne usate per addestrare il modello
    superficie_mq: float
    distanza_centro_km: float
    piano: int

# 4. le pagine: il ping-pong all'indirizzo principale, il canone all'indirizzo /canone
@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/canone")
def pagina_canone():
    return FileResponse("static/canone.html")

# 5. le rotte del ping-pong
@app.get("/ping")
def ping():
    return {"risposta": "pong"}

@app.get("/gioca")
def gioca(parola: str):
    if parola == "ping":
        return {"risposta": "pong"}
    return {"risposta": "Non ho capito: scrivi ping"}

@app.post("/gioca")
def gioca_post(colpo: Colpo):
    if colpo.parola == "ping":
        return {"risposta": "pong"}
    return {"risposta": "Non ho capito: scrivi ping"}

# 6. la previsione: riceve un appartamento e restituisce il canone stimato dal modello
@app.post("/previsione")
def previsione(appartamento: Appartamento):
    dati = pd.DataFrame([appartamento.model_dump()])
    canone = modello.predict(dati)[0]
    return {"canone_mensile": round(float(canone))}