---
name: talend-pipeline
description: Crea, clona e verifica Job/pipeline Talend Open Studio (testato come target: 8.0.1) generando pacchetti importabili con Import Items a partire da un export di riferimento. Usare quando si chiede di creare, generare o automatizzare un Job Talend, una pipeline CSV/ETL su Talend, o di preparare uno ZIP per Import Items.
---

# Skill: creazione pipeline Talend

Principio: **il formato nativo (.item/.properties) non si inventa**. Si parte sempre da un
export reale dello Studio (Export Items) e lo si clona/modifica. Un pacchetto è "riuscito" solo
dopo import, apertura grafica, compilazione ed esecuzione nello Studio. Fino ad allora è
un'ipotesi non validata.

## Flusso

1. **Specifica.** Compilare `spec.md` con: nome Job, versione, context (nome/tipo/significato),
   formato input, regole di validazione, output attesi, motivi di scarto con precedenza.
   Solo dati sintetici e file locali; nessun credenziale/DB/servizio Talend.
2. **Riferimento.** Chiedere allo sviluppatore uno ZIP di Export Items di un Job minimo
   (lettura CSV → trasformazione → scrittura CSV, e anche valid/reject se serve) fatto con la
   versione esatta dello Studio. Annotare: versione completa Studio, Java effettivo, componenti,
   opzioni di export. Checkpoint: l'export deve reimportarsi in un progetto vuoto. Senza
   riferimento verificato: fermarsi e dirlo.
3. **Logica in routine.** Mettere parsing/validazione in una routine Java (compatibile Java 8,
   senza dipendenze esterne); esempio in `assets/JobValidation.java` (normalizza codice,
   int64, un solo motivo di scarto, `multiplyExact`). Leggere i campi come String.
4. **Clonare.** `python scripts/clone_job.py riferimento.zip --old NOME_RIF --new NOME_NUOVO
   --out nuovo.zip [--version 0.1]` rinomina file e label, rigenera tutti gli identificativi
   interni coerentemente e aggiorna i riferimenti `.item#/`. Modificare poi componenti/schemi
   necessari sul contenuto estratto e includere la routine come item di tipo routine
   (copiando la struttura del riferimento, non inventandola).
5. **Controllo statico.** `python scripts/check_package.py nuovo.zip` verifica: coppie
   .item/.properties, XML ben formato, id univoci, riferimenti risolti, nessun id residuo del
   riferimento, nessun segreto evidente (password/token).
6. **Test dati.** Verificare la logica fuori dallo Studio con CSV e attesi in `assets/`
   (campione + casi limite: codice vuoto, non numerico, vuoto, negativo, overflow).
7. **Validazione nello Studio (umana).** Import in progetto vuoto → Designer corretto →
   compila/esegue senza correzioni manuali → output esatti → seconda esecuzione sostituisce
   (nessun append) → modifica grafica, salvataggio, riapertura.
8. **Verbale.** Registrare ambiente, verifiche, ogni intervento manuale (anche uno solo =
   "automazione parziale") e limiti. Estendere ai Job reali solo dopo ciclo completo riuscito.

## Regole

- Non usare `.jobscript` come prerequisito.
- Non dichiarare successo senza esito dell'Studio; riportare onestamente cosa è solo verificato
  staticamente.
- Percorsi in context (`input_file`, `output_*_file`) distinti; cartelle di destinazione già
  esistenti; output in sovrascrittura (append disattivato).
- Gli script sono scritti senza aver visto un export reale: al primo uso, confrontare l'output
  con il riferimento e correggere le assunzioni (regex degli id, estensioni) se necessario.
