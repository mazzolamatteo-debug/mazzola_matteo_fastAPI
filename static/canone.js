// canone.js - manda i dati dell'appartamento al server e scrive il canone stimato
const modulo = document.getElementById("modulo");
const risultato = document.getElementById("risultato");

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
    risultato.textContent = "Canone stimato: " + dati.canone_mensile + " € al mese";
});