# Status – Branch `taskmanager_rai`

Stand: 2026-12-06 · Phase: **P0 abgeschlossen** · nächster Schritt: P2-Sim als Grundlage, dann P1

## Was läuft

- Nur Doku: Plan, Inventar, Entscheidungen, offene Punkte.

## Was nur mit Mocks läuft

- Noch nichts.

## Was nicht geht / offen

- **P0-Gate „unveränderter Stand startet im Profil sim“: nicht möglich.** Auf `f94bc5d` gibt es kein
  Profil `sim` und keinen Simulator (Details: `docs/rai/INVENTORY.md` §8). Erster Sim-Start = P2-Gate.
- **Docker Desktop auf dem Mac reagiert nicht** (Socket-Ping läuft ins Timeout). Ich habe ihn nicht
  neu gestartet, weil das alle Container auf dem Mac stoppen würde. Sim-Läufe auf dem Mac laufen
  stattdessen über pixi (ROS 2 Jazzy nativ, RoboStack; Nav2 gibt es dort auch für arm64).
- Gefundene Fehler im alten Task-Manager: `docs/OPEN_ISSUES.md` (T1–T7, G1).

## Was Lenny prüfen sollte

```bash
git log --oneline f94bc5d..rai-p0        # drei Doku-Commits
less docs/rai/INVENTORY.md               # stimmen Ziel-Module und Fehlerliste?
```

- Docker Desktop auf dem Mac bei Gelegenheit neu starten (OPEN_ISSUES E1), falls dort Docker-Läufe gewünscht sind.
