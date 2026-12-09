# main.py - il server del ping-pong e della stima del canone
import io
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from limiti_modello import calcola_limiti, COLONNE

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

FILE_MODELLO = "modello_appartamenti.joblib"
FILE_DATI = "appartamenti_regressione.csv"

# il modello in uso: dizionario, così lo possiamo sostituire dentro le funzioni senza "global"
modello = {"oggetto": joblib.load(FILE_MODELLO), "nome": FILE_MODELLO}

# i limiti, calcolati con pandas dal CSV: nome colonna -> {"min": ..., "max": ...}
limiti = calcola_limiti(FILE_DATI)


class Appartamento(BaseModel):
    superficie_mq: float
    distanza_centro_km: float
    piano: int


@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/canone")
def pagina_canone():
    return FileResponse("static/canone.html")

@app.get("/admin")
def pagina_admin():
    return FileResponse("static/admin.html")


@app.post("/previsione")
def previsione(appartamento: Appartamento):
    # il server non si fida della pagina: controlla di nuovo i limiti
    for campo, valore in appartamento.model_dump().items():
        if not limiti[campo]["min"] <= valore <= limiti[campo]["max"]:
            raise HTTPException(status_code=400, detail=f"{campo} deve stare tra {limiti[campo]['min']} e {limiti[campo]['max']}")
    dati = pd.DataFrame([appartamento.model_dump()])
    canone = modello["oggetto"].predict(dati)[0]
    return {"canone_mensile": round(float(canone))}


@app.get("/limiti")
def leggi_limiti():
    return limiti


@app.get("/modello")
def leggi_modello():
    return {"nome": modello["nome"]}

@app.post("/modello")
async def carica_modello(file_modello: UploadFile = File(...), file_dati: UploadFile = File(...)):
    contenuto_modello = await file_modello.read()
    contenuto_dati = await file_dati.read()

    # 1. proviamo a leggere il modello
    try:
        nuovo = joblib.load(io.BytesIO(contenuto_modello))
    except Exception:
        raise HTTPException(status_code=400, detail="Il file non è un modello .joblib valido")
    if not hasattr(nuovo, "predict") or list(getattr(nuovo, "feature_names_in_", [])) != COLONNE:
        raise HTTPException(status_code=400, detail=f"Il modello deve essere stato addestrato con le colonne {COLONNE}")

    # 2. con pandas calcoliamo i limiti dal CSV (la stessa funzione di limiti_modello.py)
    try:
        nuovi_limiti = calcola_limiti(io.BytesIO(contenuto_dati))
    except Exception:
        raise HTTPException(status_code=400, detail=f"Il CSV deve avere le colonne numeriche {COLONNE}")
    if pd.isna([v for c in COLONNE for v in nuovi_limiti[c].values()]).any():
        raise HTTPException(status_code=400, detail="Il CSV ha colonne vuote: non si possono calcolare i limiti")

    # 3. tutto è valido: aggiorniamo modello e limiti (dentro i dizionari, senza global)
    modello["oggetto"] = nuovo
    modello["nome"] = file_modello.filename
    for c in COLONNE:
        limiti[c] = nuovi_limiti[c]

    # 4. salviamo i file su disco, così restano anche dopo un riavvio
    with open(FILE_MODELLO, "wb") as f:
        f.write(contenuto_modello)
    with open(FILE_DATI, "wb") as f:
        f.write(contenuto_dati)
    return {"nome": modello["nome"]}