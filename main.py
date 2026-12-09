# main.py - il server del ping-pong e della stima del canone
import io
import re
from pathlib import Path
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sklearn.linear_model import LinearRegression
# 1. creiamo l'applicazione e rendiamo raggiungibile la cartella static
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

# 2. le colonne che ogni modello usa e quella che deve prevedere
COLONNE = ["superficie_mq", "distanza_centro_km", "piano"]
OBIETTIVO = "canone_mensile"

# 2b. l'elenco dei modelli. Per ognuno teniamo: il modello, le righe usate per addestrarlo,
# il range che ha visto (calcolato da pandas) e i limiti che la pagina /canone fa rispettare
modelli = {}

def calcola_range(tabella):
    # per ogni colonna del modello, il minimo e il massimo che pandas trova nei dati
    return {
        colonna: {
            "minimo": float(tabella[colonna].min()),
            "massimo": float(tabella[colonna].max())
        }
        for colonna in COLONNE
    }

def registra_modello(nome, modello, tabella):
    # tabella = le righe con cui il modello e' stato addestrato
    range_appreso = calcola_range(tabella)
    if nome.startswith("caricato_"):
        etichetta = f"CSV caricato {nome.removeprefix('caricato_')}: {len(tabella)} righe"
    else:
        etichetta = f"CSV di base: prime {len(tabella)} righe"
    modelli[nome] = {
        "etichetta": etichetta,
        "modello": modello,
        "righe": len(tabella),
        "range": range_appreso,
        # i limiti partono uguali al range appreso, poi l'amministratore li puo' cambiare
        "limiti": {colonna: dict(valori) for colonna, valori in range_appreso.items()}
    }

# 2c. all'avvio carichiamo ogni modello della cartella "modelli", una sola volta
dati_addestramento = pd.read_csv("appartamenti_regressione.csv")
for percorso in sorted(Path("modelli").glob("*.joblib")):
    nome = percorso.stem
    csv_modello = percorso.with_suffix(".csv")
    if csv_modello.exists():
        # modello caricato dall'admin: accanto al .joblib c'e' il CSV con cui e' stato addestrato
        tabella = pd.read_csv(csv_modello)
    elif re.fullmatch(r"modello_\d+", nome):
        # modello di base: "modello_50" = addestrato con le prime 50 righe del CSV di base
        tabella = dati_addestramento.head(int(nome.split("_")[1]))
    else:
        continue  # un file .joblib che non conosciamo: lo ignoriamo
    registra_modello(nome, joblib.load(percorso), tabella)
if not modelli:
    raise RuntimeError("Nessun modello in modelli/: esegui prima python addestra_modelli.py")

# 2d. il modello in uso: all'inizio il piu' addestrato (quello con piu' righe)
in_uso = {"nome": max(modelli, key=lambda nome: modelli[nome]["righe"])}

def modello_in_uso():
    return modelli[in_uso["nome"]]

# 2e. il CSV caricato dall'admin, controllato e in attesa del pulsante "Addestra il modello"
csv_in_attesa = {}

# 3. i dati che il server riceve
class Colpo(BaseModel):
    parola: str

class Appartamento(BaseModel):
    # stessi nomi e stesso ordine delle colonne usate per addestrare il modello
    superficie_mq: float
    distanza_centro_km: float
    piano: int

class Limite(BaseModel):
    minimo: float
    massimo: float

class Limiti(BaseModel):
    # stessi nomi delle colonne del modello
    superficie_mq: Limite
    distanza_centro_km: Limite
    piano: Limite

class SceltaModello(BaseModel):
    nome: str  # il nome del modello scelto, come lo manda /modelli

class NuovoCsv(BaseModel):
    nome_file: str  # il nome del file scelto dall'amministratore
    contenuto: str  # il testo del CSV, letto dal browser

# 4. le pagine: il ping-pong all'indirizzo principale, il canone all'indirizzo /canone
@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/canone")
def pagina_canone():
    return FileResponse("static/canone.html")

@app.get("/admin")
def pagina_admin():
    return FileResponse("static/admin.html")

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

# 6. la previsione: riceve un appartamento e restituisce il canone stimato dal modello in uso
@app.post("/previsione")
def previsione(appartamento: Appartamento):
    voce = modello_in_uso()
    dati = pd.DataFrame([appartamento.model_dump()])
    canone = voce["modello"].predict(dati)[0]
    return {"canone_mensile": round(float(canone)), "righe_modello": voce["righe"]}

# 7. i modelli: la pagina /admin vede quali ci sono, ne sceglie uno o ne crea uno nuovo da un CSV
@app.get("/modelli")
def leggi_modelli():
    ordinati = sorted(modelli.items(), key=lambda coppia: coppia[1]["righe"])
    return {
        "in_uso": in_uso["nome"],
        "disponibili": [{"nome": nome, "etichetta": voce["etichetta"]} for nome, voce in ordinati]
    }

@app.post("/modello")
def scegli_modello(scelta: SceltaModello):
    if scelta.nome not in modelli:
        raise HTTPException(status_code=400, detail="Questo modello non esiste")
    in_uso["nome"] = scelta.nome
    return {"in_uso": scelta.nome, "etichetta": modelli[scelta.nome]["etichetta"]}

# 7b. passo 1: l'admin carica un CSV. Lo controlliamo e lo teniamo in attesa dell'addestramento
@app.post("/csv/carica")
def carica_csv(nuovo: NuovoCsv):
    csv_in_attesa.clear()  # un nuovo caricamento (anche se sbagliato) annulla il precedente

    # 1. pandas legge il testo del CSV. Il CSV di Excel in italiano usa ";" e la virgola
    # decimale, quello "internazionale" usa "," e il punto: li riconosciamo dalla prima riga
    contenuto = nuovo.contenuto.strip()
    if not contenuto:
        raise HTTPException(status_code=400, detail="Il file è vuoto")
    separatore = ";" if ";" in contenuto.splitlines()[0] else ","
    decimale = "," if separatore == ";" else "."
    try:
        tabella = pd.read_csv(io.StringIO(contenuto), sep=separatore, decimal=decimale)
    except ValueError:
        raise HTTPException(status_code=400, detail="Non riesco a leggere il file come CSV")

    # 2. controlliamo che ci siano le colonne giuste e che i valori siano numeri
    tabella.columns = tabella.columns.str.strip()
    richieste = COLONNE + [OBIETTIVO]
    mancanti = [colonna for colonna in richieste if colonna not in tabella.columns]
    if mancanti:
        raise HTTPException(status_code=400, detail="Mancano le colonne: " + ", ".join(mancanti))
    tabella = tabella[richieste].apply(pd.to_numeric, errors="coerce")
    if tabella.isna().any().any():
        raise HTTPException(status_code=400,
                            detail="Ci sono valori mancanti o non numerici nelle colonne richieste")
    if len(tabella) < 10:
        raise HTTPException(status_code=400, detail="Servono almeno 10 righe per addestrare il modello")

    # 3. il CSV va bene: lo teniamo da parte e rispondiamo con un riepilogo (minimi e massimi)
    csv_in_attesa["nome_file"] = nuovo.nome_file
    csv_in_attesa["tabella"] = tabella
    return {"nome_file": nuovo.nome_file, "righe": len(tabella), "range": calcola_range(tabella)}

# 7c. passo 2: l'admin preme "Addestra il modello" e il server usa il CSV caricato
@app.post("/modelli/addestra")
def addestra_modello():
    if "tabella" not in csv_in_attesa:
        raise HTTPException(status_code=400, detail="Prima carica un CSV")
    tabella = csv_in_attesa["tabella"]

    # 1. un nome per il nuovo modello, ricavato dal nome del file (e diverso da quelli che ci sono)
    base = re.sub(r"[^a-z0-9]+", "_", Path(csv_in_attesa["nome_file"]).stem.lower()).strip("_") or "csv"
    nome = "caricato_" + base
    numero = 2
    while nome in modelli:
        nome = f"caricato_{base}_{numero}"
        numero += 1

    # 2. addestriamo la regressione lineare e salviamo modello e CSV nella cartella "modelli"
    modello = LinearRegression()
    modello.fit(tabella[COLONNE], tabella[OBIETTIVO])
    Path("modelli").mkdir(exist_ok=True)
    joblib.dump(modello, f"modelli/{nome}.joblib")
    tabella.to_csv(f"modelli/{nome}.csv", index=False)
    registra_modello(nome, modello, tabella)
    csv_in_attesa.clear()  # il CSV e' stato usato
    return {"nome": nome, "etichetta": modelli[nome]["etichetta"]}

# 8. i limiti del modello in uso: la pagina /canone li legge, la pagina /admin li legge e li cambia
@app.get("/limiti")
def leggi_limiti():
    return modello_in_uso()["limiti"]

@app.get("/range-modello")
def leggi_range_modello():
    return modello_in_uso()["range"]

@app.post("/limiti")
def cambia_limiti(nuovi: Limiti):
    nuovi = nuovi.model_dump()
    for colonna, valori in nuovi.items():
        if valori["minimo"] >= valori["massimo"]:
            raise HTTPException(status_code=400,
                                detail=f"{colonna}: il minimo deve essere minore del massimo")
    modello_in_uso()["limiti"].update(nuovi)
    return modello_in_uso()["limiti"]