# limiti_modello.py - con pandas guardiamo quali valori ha visto il modello nel CSV
import pandas as pd

COLONNE = ["superficie_mq", "distanza_centro_km", "piano"]

def calcola_limiti(file_csv="appartamenti_regressione.csv"):
    df = pd.read_csv(file_csv)
    return {c: {"min": float(df[c].min()), "max": float(df[c].max())} for c in COLONNE}

if __name__ == "__main__":          # eseguito solo con: python limiti_modello.py
    df = pd.read_csv("appartamenti_regressione.csv")
    print(df[COLONNE].agg(["min", "max"]))