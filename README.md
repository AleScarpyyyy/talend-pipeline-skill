# talend-pipeline-skill

Skill per Claude Code che guida la creazione di Job/pipeline **Talend Open Studio** (target: Big Data 8.0.1) generando pacchetti importabili con *Import Items* a partire da un **export di riferimento** dello Studio.

> **Stato: sperimentale.** Il formato nativo `.item`/`.properties` è assunto, non verificato su un export reale. Un risultato è valido solo dopo import, apertura grafica, compilazione ed esecuzione nello Studio. Vedi [docs/LIMITI.md](docs/LIMITI.md).

## Contenuto
| Percorso | Descrizione |
|---|---|
| `skills/talend-pipeline/SKILL.md` | La skill: flusso in 8 passi e regole |
| `skills/talend-pipeline/scripts/clone_job.py` | Clona un Job da uno ZIP di Export Items (rinomina, rigenera id) |
| `skills/talend-pipeline/scripts/check_package.py` | Controllo statico del pacchetto |
| `skills/talend-pipeline/assets/` | Routine Java `JobValidation` e CSV di esempio |
| `examples/` | CSV di prova (campione e casi limite) con risultati attesi |
| `tests/` | Test Python (script) e Java (logica) |

## Installazione
Copia la cartella della skill:

```sh
cp -r skills/talend-pipeline ~/.claude/skills/        # globale
cp -r skills/talend-pipeline <progetto>/.claude/skills/  # per progetto
```

## Uso rapido
1. Esporta da Talend (Export Items) un Job minimo di riferimento con dati sintetici.
2. Clona e rinomina:
   ```sh
   python skills/talend-pipeline/scripts/clone_job.py rif.zip --old NOME_RIF --new NOME_NUOVO --out nuovo.zip
   ```
3. Controllo statico:
   ```sh
   python skills/talend-pipeline/scripts/check_package.py nuovo.zip rif.zip
   ```
4. Importa `nuovo.zip` nello Studio in un progetto vuoto e completa la validazione (vedi SKILL.md, passi 7-8).

Requisiti: Python 3.8+, Java 8+ (solo per i test della routine).

## Test
```sh
python -m unittest discover tests
sh tests/java/run_java_tests.sh
```

## Sicurezza
Non committare export reali (possono contenere metadati o credenziali). `.gitignore` esclude `*.zip`.

## Licenza
MIT – vedi [LICENSE](LICENSE). Talend è un marchio dei rispettivi titolari; il progetto non è affiliato.
