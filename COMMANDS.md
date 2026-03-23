# ZyquraFlow - Wichtige Kommandos

## 🚀 Projekt starten

### Docker Container starten (n8n + Qdrant)
```bash
cd /Users/steffenkraft/ZyquraFlow
docker compose up -d
```

### Docker Container stoppen
```bash
docker compose down
```

### Docker Container Status prüfen
```bash
docker compose ps
```

---

## 🐍 Backend (FastAPI)

### Backend starten
```bash
cd /Users/steffenkraft/ZyquraFlow/backend
uvicorn main:app --reload --port 8000
```

### Backend im Hintergrund starten
```bash
cd /Users/steffenkraft/ZyquraFlow/backend
uvicorn main:app --port 8000 &
```

### Dependencies installieren
```bash
cd /Users/steffenkraft/ZyquraFlow
python3 -m pip install -r requirements.txt
```

### Neue Dependency hinzufügen
```bash
python3 -m pip install <package-name>
# Dann requirements.txt aktualisieren:
python3 -m pip freeze > requirements.txt
```

---

## 🌐 Frontend

### Frontend öffnen
```bash
open /Users/steffenkraft/ZyquraFlow/frontend/index.html
```

### Mit lokalem Server (optional)
```bash
cd /Users/steffenkraft/ZyquraFlow/frontend
python3 -m http.server 3000
# Dann öffnen: http://localhost:3000
```

---

## 🔧 n8n

### n8n Web-Interface öffnen
```bash
open http://localhost:5678
```

### n8n Logs anzeigen
```bash
docker logs n8n -f
```

### n8n Container neu starten
```bash
docker restart n8n
```

---

## 📊 Qdrant (Vektordatenbank)

### Qdrant Web-Interface öffnen
```bash
open http://localhost:6333/dashboard
```

### Qdrant Logs anzeigen
```bash
docker logs qdrant -f
```

---

## 🤖 Ollama (LLMs)

### Ollama starten (falls nicht als Service)
```bash
ollama serve
```

### Modell herunterladen
```bash
ollama pull llama3.2
ollama pull nomic-embed-text
ollama pull mistral
```

### Verfügbare Modelle anzeigen
```bash
ollama list
```

### Modell testen
```bash
ollama run llama3.2
```

---

## 📁 Projektstruktur

### Alle Dateien anzeigen
```bash
cd /Users/steffenkraft/ZyquraFlow
find . -type f -o -type d | grep -v ".git" | sort
```

### Plugin-Definitionen auflisten
```bash
ls -la plugins/definitions/
```

### Data-Ordner Inhalt anzeigen
```bash
ls -la data/eingang/
ls -la data/ausgang/
ls -la data/wissen/
```

---

## 🧪 API Testen

### API Dokumentation öffnen
```bash
open http://localhost:8000/docs
```

### Plugins abrufen (curl)
```bash
curl http://localhost:8000/api/plugins
```

### Workflow ausführen (curl)
```bash
curl -X POST http://localhost:8000/api/workflows/execute \
  -H "Content-Type: application/json" \
  -d '{"workflow_id": "test", "params": {}}'
```

---

## 🔍 Debugging

### Backend Logs live anzeigen
```bash
# Backend muss im Vordergrund laufen
cd /Users/steffenkraft/ZyquraFlow/backend
uvicorn main:app --reload --port 8000
```

### Python Version prüfen
```bash
python3 --version
```

### Installierte Packages anzeigen
```bash
python3 -m pip list
```

### Port-Belegung prüfen
```bash
lsof -i :8000  # Backend
lsof -i :5678  # n8n
lsof -i :6333  # Qdrant
```

### Prozess auf Port beenden
```bash
kill -9 $(lsof -t -i:8000)
```

---

## 🧹 Aufräumen

### Docker Volumes löschen (VORSICHT: Datenverlust!)
```bash
docker compose down -v
```

### Python Cache löschen
```bash
find . -type d -name "__pycache__" -exec rm -r {} +
find . -type f -name "*.pyc" -delete
```

---

## 📦 Kompletter Start (alles auf einmal)

```bash
#!/bin/bash
cd /Users/steffenkraft/ZyquraFlow

# Docker Container starten
docker compose up -d

# Kurz warten
sleep 3

# Backend starten
cd backend
uvicorn main:app --reload --port 8000 &

# Frontend öffnen
sleep 2
open ../frontend/index.html

# Status ausgeben
echo "✅ ZyquraFlow läuft!"
echo "   Frontend:  file://$(pwd)/../frontend/index.html"
echo "   Backend:   http://localhost:8000"
echo "   n8n:       http://localhost:5678"
echo "   Qdrant:    http://localhost:6333"
```

---

## 🛑 Kompletter Stop

```bash
# Backend stoppen (falls im Hintergrund)
pkill -f "uvicorn main:app"

# Docker Container stoppen
cd /Users/steffenkraft/ZyquraFlow
docker compose down

echo "✅ ZyquraFlow gestoppt"
```

---

## 📝 Notizen

- **Backend API Docs:** http://localhost:8000/docs
- **n8n Interface:** http://localhost:5678
- **Qdrant Dashboard:** http://localhost:6333/dashboard
- **Projekt-Pfad:** `/Users/steffenkraft/ZyquraFlow`
