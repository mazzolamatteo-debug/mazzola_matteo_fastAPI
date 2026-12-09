// admin.js - sceglie il modello da usare, mostra il suo range appreso e lascia cambiare i limiti
const moduloModello = document.getElementById("modulo_modello");
const selezione = document.getElementById("modello");
const esitoModello = document.getElementById("esito_modello");
const moduloCsv = document.getElementById("modulo_csv");
const fileCsv = document.getElementById("file_csv");
const esitoCsv = document.getElementById("esito_csv");
const bottoneAddestra = document.getElementById("addestra");
const esitoAddestra = document.getElementById("esito_addestra");
const modulo = document.getElementById("modulo");
const risultato = document.getElementById("risultato");

// i nomi dei campi sono quelli delle colonne del modello
const campi = ["superficie_mq", "distanza_centro_km", "piano"];
let rangeModello = {}; // minimo e massimo visti dal modello in uso, calcolati da pandas nel server

// 1. riempiamo il menu con i modelli disponibili e scegliamo quello in uso
async function caricaModelli() {
    const risposta = await fetch("/modelli");
    const dati = await risposta.json();
    selezione.innerHTML = "";
    for (const modello of dati.disponibili) {
        const opzione = document.createElement("option");
        opzione.value = modello.nome;
        opzione.textContent = modello.etichetta;
        selezione.appendChild(opzione);
    }
    selezione.value = dati.in_uso;
}

// 2. scriviamo i limiti nelle caselle della pagina
function scriviLimiti(limiti) {
    for (const campo of campi) {
        document.getElementById(campo + "_minimo").value = limiti[campo].minimo;
        document.getElementById(campo + "_massimo").value = limiti[campo].massimo;
    }
    controllaLimiti();
}

// 3. avvisiamo se i limiti scelti escono dai valori che il modello ha visto
function controllaLimiti() {
    for (const campo of campi) {
        const minimo = Number(document.getElementById(campo + "_minimo").value);
        const massimo = Number(document.getElementById(campo + "_massimo").value);
        const avviso = document.getElementById("avviso_" + campo);
        if (minimo < rangeModello[campo].minimo || massimo > rangeModello[campo].massimo) {
            avviso.textContent = "Attenzione: i valori fuori dall'intervallo del modello "
                + "danno stime non affidabili.";
        } else {
            avviso.textContent = "";
        }
    }
}

// 4. chiediamo al server il range e i limiti del modello in uso (cambiano con il modello)
async function caricaLimiti() {
    const rispostaRange = await fetch("/range-modello");
    rangeModello = await rispostaRange.json();
    for (const campo of campi) {
        document.getElementById("appreso_" + campo).textContent =
            "Il modello ha visto valori da " + rangeModello[campo].minimo
            + " a " + rangeModello[campo].massimo;
    }
    const rispostaLimiti = await fetch("/limiti");
    scriviLimiti(await rispostaLimiti.json());
}

// 5. all'apertura della pagina carichiamo prima i modelli, poi i limiti
async function caricaPagina() {
    await caricaModelli();
    await caricaLimiti();
}
caricaPagina();

// 6. "Usa questo modello" manda la scelta al server, alla rotta /modello
moduloModello.addEventListener("submit", async function (evento) {
    evento.preventDefault(); // la pagina non si ricarica

    const risposta = await fetch("/modello", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nome: selezione.value })
    });
    const dati = await risposta.json();

    if (risposta.ok) {
        esitoModello.className = "esito";
        esitoModello.textContent = "Ora la pagina /canone usa il modello «"
            + dati.etichetta + "».";
        risultato.textContent = "";
        await caricaLimiti(); // ogni modello ha il suo range e i suoi limiti
    } else {
        esitoModello.className = "esito errore";
        esitoModello.textContent = dati.detail;
    }
});

// 7. passo 1, "Carica il CSV": mandiamo il file al server, che lo controlla e ci dice cosa contiene
moduloCsv.addEventListener("submit", async function (evento) {
    evento.preventDefault();
    esitoAddestra.textContent = "";

    const file = fileCsv.files[0];
    const contenuto = await file.text(); // il browser legge il file e ce lo da' come testo

    const risposta = await fetch("/csv/carica", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nome_file: file.name, contenuto: contenuto })
    });
    const dati = await risposta.json().catch(() => ({ detail: "Errore del server" }));

    if (risposta.ok) {
        const r = dati.range;
        esitoCsv.className = "esito";
        esitoCsv.textContent = "Caricato «" + dati.nome_file + "»: " + dati.righe + " righe. "
            + "Superficie da " + r.superficie_mq.minimo + " a " + r.superficie_mq.massimo + ", "
            + "distanza da " + r.distanza_centro_km.minimo + " a " + r.distanza_centro_km.massimo + ", "
            + "piano da " + r.piano.minimo + " a " + r.piano.massimo + ". Ora puoi addestrare il modello.";
        bottoneAddestra.disabled = false; // adesso il passo 2 e' possibile
    } else {
        esitoCsv.className = "esito errore";
        esitoCsv.textContent = dati.detail;
        bottoneAddestra.disabled = true;
    }
});

// se scegli un altro file, il passo 2 si blocca finche' non lo carichi
fileCsv.addEventListener("change", function () {
    bottoneAddestra.disabled = true;
    esitoCsv.textContent = "";
    esitoAddestra.textContent = "";
});

// 8. passo 2, "Addestra il modello": il server addestra la regressione con il CSV caricato
bottoneAddestra.addEventListener("click", async function () {
    bottoneAddestra.disabled = true; // evitiamo il doppio clic

    const risposta = await fetch("/modelli/addestra", { method: "POST" });
    const dati = await risposta.json().catch(() => ({ detail: "Errore del server" }));

    if (risposta.ok) {
        esitoCsv.textContent = "";
        esitoAddestra.className = "esito";
        esitoAddestra.textContent = "Modello creato: «" + dati.etichetta
            + "». Premi «Usa questo modello» per attivarlo.";
        moduloCsv.reset();
        await caricaModelli();       // il menu ora comprende anche il nuovo modello
        selezione.value = dati.nome; // e lo lasciamo gia' selezionato
    } else {
        esitoAddestra.className = "esito errore";
        esitoAddestra.textContent = dati.detail;
    }
});

// 9. mentre l'amministratore scrive, ricontrolliamo i limiti
modulo.addEventListener("input", controllaLimiti);

// 10. il pulsante "Usa i valori del modello" riempie le caselle con il range appreso
document.getElementById("ripristina").addEventListener("click", function () {
    scriviLimiti(rangeModello);
    risultato.className = "";
    risultato.textContent = "Valori del modello inseriti: premi «Salva i limiti» per applicarli.";
});

// 11. "Salva i limiti" manda i nuovi valori al server, alla rotta /limiti
modulo.addEventListener("submit", async function (evento) {
    evento.preventDefault();

    const limiti = {};
    for (const campo of campi) {
        limiti[campo] = {
            minimo: Number(document.getElementById(campo + "_minimo").value),
            massimo: Number(document.getElementById(campo + "_massimo").value)
        };
    }

    const risposta = await fetch("/limiti", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(limiti)
    });
    const dati = await risposta.json();

    if (risposta.ok) {
        risultato.className = "";
        risultato.textContent = "Limiti salvati: la pagina /canone usa già i nuovi valori.";
    } else {
        risultato.className = "errore"; // la classe rossa che c'è già in style.css
        risultato.textContent = dati.detail;
    }
});