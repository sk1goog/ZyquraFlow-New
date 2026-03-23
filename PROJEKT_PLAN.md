# KI-Plattform – Projektplan & Architektur

## Projektbeschreibung

Lokale, datenschutzkonforme KI-Plattform mit Plugin-System und Branchen-Extensions.
Läuft vollständig lokal auf einem Mac mini M4 – keine Cloud-Anbindung, keine externen API-Calls.
Primäre Zielgruppe: Erste Version für eine Psychotherapeutin, aber das System ist bewusst branchenneutral gehalten.

---

## Tech Stack

| Komponente | Technologie |
|---|---|
| Frontend | TypeScript (React oder Vanilla TS) |
| Backend | Python / FastAPI |
| Workflow-Engine | n8n (Docker Container) |
| Lokale LLMs | Ollama |
| Transkription | Whisper (lokal via Ollama oder eigenständig) |
| Vektordatenbank | Qdrant (Docker Container) |
| Datenhaltung | Dateisystem (JSON-Dateien) – keine Datenbank in Phase 1 |
| Containerisierung | Docker Desktop (Mac) |

---

## Systemarchitektur

```
Frontend (TypeScript)
        ↓ HTTP Request (generische API)
FastAPI Backend
        ↓ Webhook Call
n8n (Docker Container – Port 5678)
        ↓
    ├── Ollama (lokale LLMs – Port 11434)
    ├── Qdrant (Vektordatenbank – Port 6333)
    └── Lokales Dateisystem (/data/*)
```

### Wichtige Designentscheidung
Das FastAPI-Backend spricht **nie direkt** mit n8n-spezifischen Endpunkten.
Es gibt eine eigene Abstraktionsschicht (`workflow_engine.py`) die heute n8n aufruft
und morgen durch eine andere Engine ersetzt werden könnte – ohne dass das Frontend etwas merkt.

---

## Projektstruktur

```
/projekt
  /backend
    main.py                    # FastAPI App
    workflow_engine.py         # Abstraktion zu n8n
    plugin_loader.py           # Lädt Plugin-JSON-Dateien
    /routers
      workflows.py             # /api/workflows Endpunkte
      extensions.py            # /api/extensions Endpunkte
  
  /frontend
    index.html
    /src
      app.ts                   # Hauptlogik
      plugin_renderer.ts       # Rendert Plugin-Parameter als UI
      api_client.ts            # Kommunikation mit Backend
    /styles
      main.css
  
  /plugins
    /workflows                 # n8n Workflow JSON-Dateien
      transkription.json
      dokument_klassifizierung.json
      rag_update.json
    /definitions               # Plugin-Beschreibungsdateien
      transkription.json
      dokument_klassifizierung.json
      rag_update.json
  
  /extensions
    /basis                     # Standard ohne Extension
      extension.json
    /therapie                  # Therapeuten-Extension
      extension.json
      /prompts
        sitzungsbericht.txt
        erstgespraech.txt
        verlaufsbericht.txt
      /templates
        bericht_vorlage.docx
  
  /data                        # Lokales Dateisystem
    /eingang                   # Input-Ordner
    /ausgang                   # Output-Ordner
    /wissen                    # RAG Wissensbasis
      /allgemein
      /leitlinien
      /fachliteratur
    /berichte                  # Fertige Berichte
  
  /n8n                         # n8n Konfiguration
    docker-compose.yml
  
  docker-compose.yml           # Startet alle Container
  start.sh                     # Ein-Klick-Start
  README.md
```

---

## Plugin-System

### Konzept
Jeder Workflow wird durch zwei Dateien beschrieben:
1. Eine **n8n JSON-Datei** (der eigentliche Workflow)
2. Eine **Plugin-Definitionsdatei** (beschreibt Parameter für das UI)

Die Web-App kennt keine Workflows namentlich – sie liest alle Plugin-Definitionen
aus dem `/plugins/definitions/` Ordner und rendert das UI automatisch daraus.

### Plugin-Definitionsdatei (Beispiel)

```json
{
  "id": "transkription-bericht",
  "name": "Transkription + Bericht",
  "beschreibung": "Audio-Datei transkribieren und strukturierten Bericht erstellen",
  "icon": "🎙️",
  "webhook_id": "transkription-bericht",
  "kategorie": "dokumentation",
  "aktiv": true,
  
  "parameter": [
    {
      "id": "audio_datei",
      "label": "Audio-Datei",
      "typ": "datei",
      "erlaubte_typen": ["mp3", "wav", "m4a", "mp4"],
      "pflichtfeld": true
    },
    {
      "id": "bericht_typ",
      "label": "Berichtstyp",
      "typ": "auswahl",
      "optionen": ["Sitzungsbericht", "Erstgespräch", "Verlaufsbericht"],
      "standard": "Sitzungsbericht",
      "pflichtfeld": true
    },
    {
      "id": "sprache",
      "label": "Sprache",
      "typ": "auswahl",
      "optionen": ["Deutsch", "Englisch"],
      "standard": "Deutsch",
      "pflichtfeld": false
    }
  ]
}
```

### Unterstützte Parameter-Typen
- `datei` → Datei-Upload-Dialog
- `ordner` → Ordner-Auswahl-Dialog
- `text` → Einfaches Textfeld
- `auswahl` → Dropdown-Menü
- `liste` → Editierbare Tag-Liste
- `checkbox` → An/Aus Schalter
- `zahl` → Zahlen-Eingabe

### Neuen Workflow hinzufügen (kein Code nötig)
1. Workflow in n8n bauen und exportieren → `/plugins/workflows/mein_workflow.json`
2. Plugin-Definition anlegen → `/plugins/definitions/mein_workflow.json`
3. App neu laden → neuer Button erscheint automatisch

---

## Extension-System

### Konzept
Die Basis-App ist branchenneutral. Eine Extension überschreibt:
- Prompts (was ans LLM geschickt wird)
- Sichtbare Workflows (welche Plugins angezeigt werden)
- UI-Texte und Bezeichnungen
- Vorlagen und Templates

### Extension-Definitionsdatei (Beispiel Therapie)

```json
{
  "id": "therapie",
  "name": "Psychotherapie",
  "version": "1.0",
  "beschreibung": "Erweiterung für psychotherapeutische Praxen",
  "aktiviert": true,
  
  "sichtbare_workflows": [
    "transkription-bericht",
    "dokument-klassifizierung",
    "rag-abfrage",
    "chat-assistent"
  ],
  
  "prompt_overrides": {
    "transkription-bericht": "prompts/sitzungsbericht.txt",
    "erstgespraech": "prompts/erstgespraech.txt"
  },
  
  "prompt_variablen": {
    "berichtsformat": "ICD-10 konform",
    "fachsprache": "psychotherapeutisch",
    "pflichtabschnitte": ["Anlass", "Verlauf", "Interventionen", "Nächste Schritte"]
  },
  
  "ui": {
    "titel": "Therapie-Assistent",
    "willkommenstext": "Willkommen in Ihrem KI-Assistenten für die Psychotherapiepraxis"
  }
}
```

### Extension beim Start auswählen
Beim ersten Start der App erscheint eine Auswahlmaske mit allen verfügbaren Extensions.
Die Wahl wird lokal gespeichert und kann jederzeit geändert werden.

---

## Backend API (FastAPI)

### Endpunkte

```
GET  /api/plugins              → Alle verfügbaren Plugin-Definitionen
GET  /api/plugins/{id}         → Einzelnes Plugin
POST /api/workflows/execute    → Workflow ausführen
GET  /api/workflows/{id}/status → Status einer Ausführung

GET  /api/extensions           → Alle verfügbaren Extensions
POST /api/extensions/activate  → Extension aktivieren

GET  /api/rag/status           → Status der Wissensbasis
POST /api/rag/update           → Wissensbasis aktualisieren
```

### Zentrale Abstraktionsschicht

```python
# workflow_engine.py
class WorkflowEngine:
    async def execute(self, workflow_id: str, params: dict) -> dict:
        # Heute: leitet an n8n weiter
        # Morgen: könnte KI-Agent oder andere Engine sein
        # Das Frontend merkt nichts davon
        webhook_url = f"http://localhost:5678/webhook/{workflow_id}"
        response = await httpx.post(webhook_url, json=params)
        return response.json()
```

---

## n8n Setup (Docker)

### docker-compose.yml

```yaml
version: '3.8'

services:
  n8n:
    image: docker.n8n.io/n8nio/n8n
    ports:
      - "5678:5678"
    volumes:
      - n8n_data:/home/node/.n8n
      - ./data:/data/shared
    environment:
      - N8N_HOST=localhost
      - N8N_PORT=5678
      - N8N_PROTOCOL=http
      - GENERIC_TIMEZONE=Europe/Berlin
    extra_hosts:
      - "host.docker.internal:host-gateway"
    restart: unless-stopped

  qdrant:
    image: qdrant/qdrant
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage
    restart: unless-stopped

volumes:
  n8n_data:
  qdrant_data:
```

### Start-Skript (start.sh)

```bash
#!/bin/bash
echo "🚀 Starte KI-Plattform..."

# Container starten
docker compose up -d

# Ollama starten (falls nicht als Service)
ollama serve &

# Backend starten
cd backend && uvicorn main:app --reload --port 8000 &

# Kurz warten
sleep 2

# Browser öffnen
open http://localhost:3000

echo "✅ Alles läuft!"
echo "   Frontend:  http://localhost:3000"
echo "   Backend:   http://localhost:8000"
echo "   n8n:       http://localhost:5678"
echo "   Qdrant:    http://localhost:6333"
```

---

## RAG Pipeline

### Konzept
Ein lokaler Ordner (`/data/wissen/`) dient als Wissensbasis.
Neue Dokumente werden automatisch oder manuell in die Vektordatenbank aufgenommen.

### Zwei Modi

**Automatisch (Ordnerüberwachung):**
```
n8n Watch-Folder-Node überwacht /data/wissen/
        ↓ Neue Datei erkannt
Text extrahieren (PDF, DOCX, TXT)
        ↓
In Chunks aufteilen (500 Tokens mit Overlap)
        ↓
Embeddings erstellen (Ollama: nomic-embed-text)
        ↓
In Qdrant speichern mit Metadaten:
  - Dateipfad
  - Unterordner (= Kategorie)
  - Änderungsdatum
  - Chunk-Nummer
```

**Manuell (Button in Web-App):**
```
"Wissensbasis aktualisieren" klicken
        ↓
n8n scannt kompletten /data/wissen/ Ordner
        ↓
Vergleicht Änderungsdaten mit Index
        ↓
Nur neue/geänderte Dateien verarbeiten
        ↓
Qdrant aktualisieren
```

### Abfrage (Inferenz)
```
Frage eingeben
        ↓
Frage → Embedding (Ollama)
        ↓
Qdrant: Top-5 ähnlichste Chunks finden
        ↓
Ollama LLM: Frage + Chunks → Antwort
        ↓
Antwort + Quellenangaben zurück
```

---

## Empfohlene Ollama Modelle

| Zweck | Modell | Größe | RAM |
|---|---|---|---|
| LLM (Deutsch) | `llama3.2` | 2GB | ab 8GB |
| LLM (besser) | `mistral` | 4GB | ab 16GB |
| Embeddings | `nomic-embed-text` | 274MB | minimal |
| Transkription | Whisper via `faster-whisper` | 1-3GB | ab 8GB |

---

## Datenschutz & Sicherheit

- Kein Datenverkehr nach außen (alles lokal)
- Keine Cloud-APIs
- Keine Telemetrie (n8n Telemetrie deaktiviert)
- Patientendaten verlassen den Mac nie
- Backup: Einfaches Kopieren der `/data/` Ordner und Docker Volumes

---

## Heutige Aufgaben (Abend-Session)

### Schritt 1: Infrastruktur (ca. 45 Min)
- [ ] Docker Desktop installieren und starten
- [ ] `docker-compose.yml` anlegen und ausführen
- [ ] n8n unter http://localhost:5678 aufrufen und Account anlegen
- [ ] Ollama installieren: https://ollama.com
- [ ] Erstes Modell laden: `ollama pull llama3.2`
- [ ] Embedding-Modell laden: `ollama pull nomic-embed-text`

### Schritt 2: n8n-MCP in Windsurf einrichten (ca. 30 Min)
- [ ] Node.js installieren (falls nicht vorhanden)
- [ ] MCP-Konfiguration in Windsurf Settings eintragen
- [ ] Verbindung testen: "Liste alle n8n Workflows" in Windsurf

### Schritt 3: Erster Prototyp-Workflow (ca. 45 Min)
- [ ] In Windsurf per Prompt bauen lassen:
  "Baue einen n8n Workflow der eine Textdatei aus /data/eingang liest,
   den Inhalt per Ollama zusammenfasst und die Zusammenfassung
   als neue Textdatei in /data/ausgang speichert"
- [ ] Workflow in n8n importieren und testen

### Schritt 4: FastAPI Grundgerüst (ca. 30 Min)
- [ ] Projektstruktur anlegen lassen
- [ ] Plugin-Loader implementieren lassen
- [ ] Generischen Workflow-Execute-Endpunkt bauen lassen
- [ ] Mit erstem Plugin-JSON testen

### Schritt 5: Frontend Grundstruktur (ca. 30 Min)
- [ ] Einfache Startseite mit Plugin-Karten
- [ ] Erstes Plugin als Button rendern
- [ ] Button triggert Workflow über Backend
- [ ] Ergebnis wird angezeigt

---

## Windsurf Hinweise

### MCP-Konfiguration für n8n
In Windsurf Settings → MCP folgendes eintragen:

```json
{
  "mcpServers": {
    "n8n-mcp": {
      "command": "npx",
      "args": ["n8n-mcp"],
      "env": {
        "MCP_MODE": "stdio",
        "LOG_LEVEL": "error",
        "DISABLE_CONSOLE_OUTPUT": "true",
        "N8N_API_URL": "http://localhost:5678",
        "N8N_API_KEY": "DEIN_N8N_API_KEY"
      }
    }
  }
}
```

### Gute Prompts für Workflow-Erstellung
- "Baue einen n8n Workflow der [konkrete Beschreibung]"
- "Der Workflow soll lokal laufen und Ollama unter http://localhost:11434 verwenden"
- "Speichere Ergebnisse im lokalen Dateisystem unter /data/ausgang"
- "Füge Fehlerbehandlung hinzu"

---

## Nächste Schritte nach der heutigen Session

1. Weitere Workflows bauen (Transkription, Dokumentklassifizierung)
2. RAG-Pipeline aufsetzen
3. Extension-System implementieren
4. Therapie-Extension als erste Extension bauen
5. UI verfeinern

---

*Erstellt als Projektplan für die erste Entwicklungssession*
