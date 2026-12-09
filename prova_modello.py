# prova_modello.py - carichiamo il modello e facciamo una previsione, senza server
import joblib
import pandas as pd
modello = joblib.load("modello_appartamenti.joblib")
print(modello) # che cosa c'è nel file?
print(modello.feature_names_in_) # le colonne che il modello si aspetta
print(modello.coef_) # i coefficienti, uno per colonna
print(modello.intercept_) # l'intercetta
appartamento = pd.DataFrame([{
    "superficie_mq": 80,
    "distanza_centro_km": 3,
    "piano": 4
}])
print(modello.predict(appartamento)) # il canone previsto, in euro al mese