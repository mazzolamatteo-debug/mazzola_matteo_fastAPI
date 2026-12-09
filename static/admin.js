const NOMI = {
    superficie_mq: "Superficie (mq)",
    distanza_centro_km: "Distanza dal centro (km)",
    piano: "Piano"
};
const moduloModello = document.getElementById("modulo_modello");
const risultatoModello = document.getElementById("risultato_modello");
const modelloAttivo = document.getElementById("modello_attivo");
const report = document.getElementById("report");

// 1. mostriamo quale modello è in uso
async function caricaModello() {
    const dati = await (await fetch("/modello")).json();
    modelloAttivo.textContent = "Modello in uso: " + dati.nome;
}

// 2. costruiamo il report: una riga di tabella per ogni colonna
async function caricaReport() {
    const limiti = await (await fetch("/limiti")).json();
    report.innerHTML = "";
    for (const campo in limiti) {
        const riga = document.createElement("tr");
        riga.innerHTML = "<td>" + NOMI[campo] + "</td><td>" + limiti[campo].min + "</td><td>" + limiti[campo].max + "</td>";
        report.appendChild(riga);
    }
}

// 3. carichiamo modello e CSV sul server; il server ricalcola i limiti e noi aggiorniamo il report
moduloModello.addEventListener("submit", async function (evento) {
    evento.preventDefault();
    const formData = new FormData();
    formData.append("file_modello", document.getElementById("file_modello").files[0]);
    formData.append("file_dati", document.getElementById("file_dati").files[0]);
    const risposta = await fetch("/modello", {
        method: "POST",
        body: formData                      // niente Content-Type: lo mette da solo il browser
    });
    const dati = await risposta.json();
    if (risposta.ok) {
        risultatoModello.className = "";
        risultatoModello.textContent = "Modello caricato: " + dati.nome + ". Limiti aggiornati.";
        caricaModello();
        caricaReport();
    } else {
        risultatoModello.className = "errore";
        risultatoModello.textContent = dati.detail;
    }
});

caricaModello();
caricaReport();