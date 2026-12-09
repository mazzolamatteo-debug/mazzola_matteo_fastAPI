// canone.js - slider limitati dal modello, manda i dati al server e scrive il canone stimato
const COLONNE = ["superficie_mq", "distanza_centro_km", "piano"];
const modulo = document.getElementById("modulo");
const risultato = document.getElementById("risultato");

// scrive accanto al nome del campo il valore dello slider
function mostraValore(campo) {
    document.getElementById("valore_" + campo).textContent = document.getElementById(campo).value;
}

// 0. appena la pagina si apre, chiediamo i limiti al server e li mettiamo negli slider
async function impostaSlider() {
    const limiti = await (await fetch("/limiti")).json();
    for (const campo of COLONNE) {
        const slider = document.getElementById(campo);
        slider.min = limiti[campo].min;
        slider.max = limiti[campo].max;
        slider.value = (limiti[campo].min + limiti[campo].max) / 2;   // parte a metà
        mostraValore(campo);
        slider.addEventListener("input", function () { mostraValore(campo); });
    }
}
impostaSlider();

modulo.addEventListener("submit", async function (evento) {
    evento.preventDefault(); // la pagina non si ricarica

    // 1. raccogliamo i valori degli slider, con i nomi dei campi della classe Appartamento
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
    if (risposta.ok) {
        risultato.className = "";
        risultato.textContent = "Canone stimato: " + dati.canone_mensile + " € al mese";
    } else {
        risultato.className = "errore";
        risultato.textContent = dati.detail;
    }
});