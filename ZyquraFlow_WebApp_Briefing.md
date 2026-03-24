# ZyquraFlow_ — Architektur & Frontend-Briefing

## Kontext & Vision

**ZyquraFlow_** ist eine lokale KI-Pipeline-Plattform. Sie dient als universelle Benutzeroberfläche für alle lokal betriebenen KI-Workflows — von der einfachen Dateiverarbeitung bis hin zu komplexen mehrstufigen Automatisierungen.

### Was ZyquraFlow_ können soll (Gesamtvision)
- **Dokumente verarbeiten** — Transkription, Zusammenfassung, Klassifizierung, Umbenennung
- **Audio/Video transkribieren** — und daraus strukturierte Reports erstellen 
- **Dateien klassifizieren & sortieren** — automatisch ins richtige Verzeichnis ablegen
- **Texte analysieren & aufbereiten** — Zusammenfassungen, Extraktion, Transformation
- **Datenbank-Chat** — später: ein integrierter Chat-Assistent der direkt lokale Datenbanken und Wissensspeicher befragen kann
- **Erweiterbar** — jeder neue KI-Workflow lässt sich als neue Pipeline einbinden

Die Workflows laufen in **n8n** (lokal via Docker) und werden über Webhooks gesteuert.

### Aktueller Stand
- ✅ **NATN-Workflow** läuft end-to-end (Audio → Transkription → Report)
- ✅ **API-Backend** vorhanden
- ✅ **Frontend-Grundgerüst / Mockup** vorhanden — noch nicht dem Zielzustand entsprechend

Wir setzen auf dem bestehenden Grundgerüst auf und entwickeln es zum vollständigen Interface weiter.

---

## Ziel dieses Briefings

Aufbau der ZYRA Flow Web-App als saubere, moderne und erweiterbare Benutzeroberfläche für alle jetzigen und zukünftigen KI-Pipelines.

---

## Tech-Stack

| Schicht | Technologie |
|---|---|
| Workflow-Engine | n8n (lokal, Docker, Port 5678) |
| Backend | bestehendes API-Backend |
| Frontend | React + Tailwind CSS |
| Workflow-Config | JSON-Dateien pro Workflow |

---

## Erweiterungs-Roadmap (Gesamtbild)

Die App wird schrittweise ausgebaut. Die Reihenfolge orientiert sich an bereits vorhandenen Workflows:

| Phase | Feature |
|---|---|
| 1 — Jetzt | Kern-UI: Datei-Input, Workflow-Auswahl, Parameter, Status, Output |
| 2 | Weitere Pipelines einbinden (Klassifizierung, Zusammenfassung, ...) |
| 3 | Ergebnis-Archiv / Dateimanagement |
| 4 | Chat-Assistent für lokale Datenbanken & Wissensspeicher |

---

## UI-Konzept

Die App soll sich anfühlen wie ein **lokaler Datei-Processor** — kein Upload/Download-Tool, sondern ein Arbeitsbereich. Dateien werden reingegeben, die Pipeline verarbeitet sie, Ergebnisse werden lokal gespeichert oder archiviert.

### Layout: Zwei-Zonen-Ansicht

```
┌─────────────────────┐    ┌─────────────────────┐
│      EINGANG        │    │     ERGEBNISSE      │
│                     │    │                     │
│  Workflow wählen    │    │  datei1.mp3         │
│                     │    │  ⏳ Läuft 1:23 min  │
│  Drop-Zone          │    │                     │
│  (Drag & Drop,      │    │  datei2.mp3         │
│   Ordner, Auswahl)  │    │  ✅ Fertig          │
│                     │    │  [Speichern]        │
│  Parameter          │    │                     │
│  (workflow-spezif.) │    │  datei3.mp3         │
│                     │    │  ❌ Fehler          │
│  [Starten]          │    │                     │
└─────────────────────┘    └─────────────────────┘
```

---

## Zone 1 — Eingang

### Workflow-Auswahl
- Der User wählt zuerst den gewünschten Workflow aus (Dropdown oder Kachelauswahl)
- Danach werden die workflow-spezifischen Parameter angezeigt

### Datei-Input (drei Wege)
1. **Drag & Drop** — Dateien oder Ordner in die Drop-Zone ziehen
2. **Datei-Auswahl** — klassischer Datei-Browser-Dialog
3. **Ordner-Auswahl** — ganzen Ordner mit Dateien selektieren

### Parameter
- Werden dynamisch aus der JSON-Config des gewählten Workflows gerendert
- Beispiel-Feldtypen: Dropdown, Checkbox, Textfeld
- Sind workflow-spezifisch — jeder Workflow hat seine eigenen Parameter

### Start
- Button "Pipeline starten" übergibt Dateien + gewählte Parameter an n8n via Webhook

---

## Zone 2 — Ergebnisse

### Status pro Datei
- **⏳ Läuft** — animierter Spinner + hochzählender Timer ("Läuft seit 1:23 min")
- **✅ Fertig** — Output verfügbar, Speichern-Option erscheint
- **❌ Fehler** — Fehlermeldung anzeigen

### Fortschrittsanzeige
Kein echter Fortschrittsbalken (da n8n keine Zwischenschritte liefert), stattdessen:
- Pulsierender Status-Indikator ("läuft noch")
- Elapsed Timer — gibt Orientierung ohne falsche Präzision

### Output-Aktionen
- Ergebnis-Dateien lokal speichern
- In Archiv/Zielordner ablegen
- Direkte Vorschau (je nach Output-Typ)

---

## Workflow-Konfiguration

### Prinzip
Jeder Workflow wird durch eine JSON-Datei definiert. Diese Dateien werden vom Entwickler gepflegt und von der UI automatisch eingelesen und gerendert. **Neuen Workflow hinzufügen = neue JSON-Datei anlegen. Kein Code anfassen.**

### Ordnerstruktur
```
/workflows
  transkription.json
  klassifizierung.json
  weiterer-workflow.json
```

### JSON-Schema (Beispiel)
```json
{
  "name": "Transkription",
  "description": "Transkribiert Audiodateien und erstellt einen strukturierten Report",
  "webhook": "http://localhost:5678/webhook/transkription",
  "parameters": [
    {
      "key": "output_format",
      "label": "Berichtsformat",
      "type": "dropdown",
      "options": ["DOCX", "PDF", "HTML"]
    },
    {
      "key": "language",
      "label": "Sprache",
      "type": "dropdown",
      "options": ["Deutsch", "Englisch"]
    }
  ]
}
```

### Datenfluss beim Start
Wenn der User auf "Starten" klickt, sendet die UI an den n8n-Webhook:
```json
{
  "file": "dateiname.mp3",
  "output_format": "PDF",
  "language": "Deutsch"
}
```
n8n empfängt die Parameter und verarbeitet sie im Workflow.

---

## Technische Hinweise

### CORS
n8n läuft auf `localhost:5678`, React auf `localhost:3000`. Der Browser blockiert cross-origin Requests. Lösung: CORS in n8n konfigurieren oder Proxy in der React-Dev-Config einrichten.

### Status-Polling
Da n8n keine Push-Benachrichtigungen sendet, pollt das Frontend regelmäßig den Execution-Status über die n8n API oder das eigene Backend.

---

## Implementierungs-Reihenfolge (empfohlen)

1. **Workflow-Config-System** — JSON-Dateien definieren, UI liest und rendert sie dynamisch
2. **Eingang-Zone** — Drop-Zone + Parameter-Rendering + Webhook-Trigger
3. **Status-Anzeige** — Spinner + Timer pro Datei
4. **Ergebnis-Zone** — Output anzeigen + Speichern-Funktionalität
5. **Polish** — Design, Fehlerbehandlung, Edge Cases
