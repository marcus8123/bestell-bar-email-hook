# bestell-bar-email-hook

Kleines Python-Skript, das ungelesene E-Mails von **bestell.bar** über IMAP
abruft, Betreff, ersten Preis und ersten Produktlink herauszieht und das
Ergebnis als JSON an einen Webhook schickt. Erst nach erfolgreichem Webhook-Post
wird die E-Mail als gelesen markiert.

## Ablauf

```
IMAP-Postfach (UNSEEN, FROM bestell.bar)
  -> E-Mail laden und dekodieren (Betreff, Text-/HTML-Body)
  -> ersten Preis (z. B. 49,99 €) und ersten geeigneten Link suchen
  -> JSON an WEBHOOK_URL senden
  -> bei Erfolg: E-Mail als \Seen markieren
```

Das Skript ist ein **One-Shot**: Es läuft einmal durch und beendet sich.
Für wiederholte Abrufe regelmäßig aufrufen, z. B. per Cron oder in einer
eigenen Schleife – eine eingebaute Schleife oder ein Daemon gibt es nicht.

## Voraussetzungen

- Python 3.10 oder neuer (nutzt `str | None` und `list[str]`)
- `requests` (siehe `requirements.txt`)
- IMAP-Zugang per SSL (Port 993 üblich) – bei Gmail & Co. ein
  App-Passwort statt des Kontopassworts verwenden

## Konfiguration

Alle Einstellungen kommen aus Umgebungsvariablen. Die im Code hinterlegten
Standardwerte sind Platzhalter (`imap.example.com`, `bot@example.com`, …) und
müssen ersetzt werden:

| Variable        | Bedeutung                                    | Standard              |
|-----------------|----------------------------------------------|-----------------------|
| `IMAP_HOST`     | IMAP-Server                                  | `imap.example.com`    |
| `IMAP_USER`     | E-Mail-Adresse des Postfachs                 | `bot@example.com`     |
| `IMAP_PASS`     | Passwort / App-Passwort                      | `geheim` (Platzhalter)|
| `IMAP_MAILBOX`  | Postfach / Ordner                            | `INBOX`               |
| `WEBHOOK_URL`   | Ziel-URL für den JSON-Post                   | `https://webhook.example.com/bestellbar` |

Beispiel:

```bash
export IMAP_HOST="imap.example.com"
export IMAP_USER="bot@example.com"
export IMAP_PASS="..."
export IMAP_MAILBOX="INBOX"
export WEBHOOK_URL="https://example.com/webhook/bestellbar"
python3 bestellbar_email_hook.py
```

## Webhook-Payload

```json
{
  "source": "bestell.bar",
  "subject": "…",
  "price": "49,99 €",
  "url": "https://…"
}
```

`price` und `url` sind `null`, wenn nichts gefunden wurde. Der Preis ist der
**erste** Treffer des Regexes in Betreff + Body; der Link ist der erste
http(s)-Link, der nicht nach Abmeldung, Impressum, Datenschutz oder
bestell.bar selbst aussieht.

## Grenzen

- Kein Retry: Schlägt der Webhook-Post fehl, bleibt die E-Mail ungelesen
  und wird beim nächsten Lauf erneut versucht.
- Heuristik statt echtem HTML-/Shop-Parsing: Preis und Link können bei
  ungewöhnlichen E-Mail-Layouts danebenliegen.
- Nur ungelesene Mails vom Absender `bestell.bar` werden verarbeitet.
- Keine Logging-/Statusausgabe – bei Problemen hilft `python3 -v` oder
  ein eigener Debugger; das Skript wirft Fehler bewusst weiter.

## Sicherheit

Secrets gehören ausschließlich in Umgebungsvariablen, niemals ins Repo.
`.env`-Dateien und Passwörter sind in `.gitignore` aufgenommen.

## Lizenz

MIT – siehe `LICENSE`.
