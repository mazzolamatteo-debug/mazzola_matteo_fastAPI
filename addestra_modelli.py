# addestra_modelli.py - addestra lo stesso modello (regressione lineare) con piu' o meno righe del CSV
# si lancia una volta sola: python addestra_modelli.py
from pathlib import Path
import joblib
import pandas as pd
from sklearn.linear_model import LinearRegression

dati = pd.read_csv("appartamenti_regressione.csv")
# le stesse colonne del modello originale (la colonna "locali" non viene usata)
colonne = ["superficie_mq", "distanza_centro_km", "piano"]
Path("modelli").mkdir(exist_ok=True)

# ogni modello vede solo le prime N righe del CSV: meno righe = meno addestrato
for righe in [20, 50, 100, len(dati)]:
    visti = dati.head(righe)
    modello = LinearRegression()
    modello.fit(visti[colonne], visti["canone_mensile"])
    joblib.dump(modello, f"modelli/modello_{righe}.joblib")
    print(f"modello_{righe}.joblib | coefficienti {modello.coef_.round(1)} | intercetta {modello.intercept_:.0f}")