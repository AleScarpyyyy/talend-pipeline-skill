# Contribuire

- Non committare export reali (`*.zip` è ignorato): possono contenere dati aziendali. Usare solo Job di prova con dati sintetici.
- Ogni modifica agli script deve avere un test in `tests/` (`python -m unittest discover tests`).
- Se un'assunzione sul formato nativo viene confermata o smentita da un export reale, aggiornare `docs/LIMITI.md` e `SKILL.md`.
- Segnalare nelle issue: versione esatta dello Studio, versione Java, componenti usati, opzioni di export.
