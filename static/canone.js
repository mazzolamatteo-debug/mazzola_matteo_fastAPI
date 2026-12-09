// canone.js - manda i dati dell'appartamento al server e scrive il canone stimato
const modulo = document.getElementById("modulo");
const risultato = document.getElementById("risultato");

// 0. appena la pagina si apre, chiediamo al server i limiti e li mettiamo negli input
async function caricaLimiti() {
    const risposta = await fetch("/limiti");
    const limiti = await risposta.json();
    for (const campo in limiti) {
        // gli id degli input sono uguali ai nomi delle colonne del modello
        const input = document.getElementById(campo);
        input.min = limiti[campo].minimo;
        input.max = limiti[campo].massimo;
        input.placeholder = limiti[campo].minimo + " - " + limiti[campo].massimo;
    }
}
caricaLimiti();

modulo.addEventListener("submit", async function (evento) {
    evento.preventDefault(); // la pagina non si ricarica

    // 1. raccogliamo i dati del modulo, con i nomi dei campi della classe Appartamento
    const appartamento = {
        superficie_mq: Number(document.getElementById("superficie_mq").value),
        distanza_centro_km: Number(document.getElementById("distanza_centro_km").value),
        piano: Number(document.getElementById("piano").value)
    };

    // 2. li mandiamo al server, alla rotta /previsione
    const risposta = await fetch("/previsione", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(appartamento)
    });
    
    // 3. leggiamo la risposta e la scriviamo nella pagina
    const dati = await risposta.json();
    risultato.textContent = "Canone stimato: " + dati.canone_mensile + " € al mese"
        + " (modello addestrato con " + dati.righe_modello + " righe)";
});