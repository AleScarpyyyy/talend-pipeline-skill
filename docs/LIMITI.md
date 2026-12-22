# Stato di validazione e limiti

| Elemento | Stato |
|---|---|
| Logica `JobValidation` (campione + casi limite) | Verificata fuori dallo Studio (Java 17) |
| `clone_job.py` / `check_package.py` | Provati solo su ZIP sintetico |
| Formato nativo `.item` / `.properties` | **Assunto, non verificato** (id `_`+22 caratteri, nomi `<Job>_<ver>.item`) |
| Import, apertura grafica, compilazione, esecuzione in Talend Open Studio for Big Data 8.0.1 | **Non eseguiti** |
| Routine come item nel pacchetto | Non implementato: copiare la struttura dall'export di riferimento |

Un pacchetto è considerato riuscito solo dopo import in progetto vuoto, apertura nel Designer, compilazione, esecuzione, seconda esecuzione senza duplicati, modifica e salvataggio grafici. Ogni intervento manuale classifica la prova come "automazione parziale".
