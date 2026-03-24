import subprocess
import json
import os
import re
from pathlib import Path
from uuid import uuid4
from typing import Optional

import httpx
from fastapi import FastAPI, File, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from plugin_loader import PluginLoader
from workflow_engine import WorkflowEngine

app = FastAPI(title="ZyquraFlow API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

plugin_loader = PluginLoader()
workflow_engine = WorkflowEngine()
project_root = Path(__file__).resolve().parent.parent


def normalize_report_language(value: Optional[str]) -> str:
    if not value:
        return "de"
    lowered = value.strip().lower()
    if lowered in {"englisch", "english", "en"}:
        return "en"
    return "de"


def read_local_n8n_api_key() -> Optional[str]:
    credentials_file = project_root / "Zugangsdaten.md"
    if not credentials_file.exists():
        return None

    try:
        content = credentials_file.read_text(encoding="utf-8")
    except Exception:
        return None

    match = re.search(r"```text\s*\n([^\n]+)", content)
    if not match:
        return None

    api_key = match.group(1).strip()
    return api_key or None


def patch_transcription_workflow_nodes(workflow_payload: dict) -> tuple[dict, list[str]]:
    changed_nodes: list[str] = []

    ollama_json_body = (
        "={{ { model: 'qwen2.5:14b-instruct', prompt: "
        "'You are a professional reporting assistant.\\n\\n' + "
        "'Language selection: ' + ($('Webhook').item.json.body.language || 'Deutsch') + '.\\n' + "
        "'Requested output format: ' + ($('Webhook').item.json.body.output_format || 'PDF') + '.\\n\\n' + "
        "'Write the report language exactly as requested:\\n' + "
        "'- If language is Englisch, write fully in English.\\n' + "
        "'- Otherwise write fully in German.\\n\\n' + "
        "'Create a structured report with sections:\\n' + "
        "'1. Summary (3-5 sentences)\\n' + "
        "'2. Main topics\\n' + "
        "'3. Key points\\n' + "
        "'4. Next steps (if identifiable)\\n\\n' + "
        "'If output_format is HTML, return clean HTML without markdown fences.\\n' + "
        "'If output_format is PDF or DOCX, return clean plain text suitable for downstream conversion.\\n\\n' + "
        "'Transcript:\\n' + ($json.stdout || ''), stream: false } }}"
    )

    for node in workflow_payload.get("nodes", []):
        node_name = node.get("name")
        node_type = node.get("type")
        params = node.setdefault("parameters", {})

        if node_name == "Whisper Transkription" and node_type == "n8n-nodes-base.httpRequest":
            desired_json_body = "={{ { dateipfad: $json.body.dateipfad, modell: ($json.body.modell || 'small'), language: ($json.body.language || 'Deutsch') } }}"
            if params.get("jsonBody") != desired_json_body:
                params["jsonBody"] = desired_json_body
                changed_nodes.append(node_name)

        elif node_name == "Transkript lesen" and node_type == "n8n-nodes-base.readWriteFile":
            desired_file_path = "={{ $json.transkript_datei }}"
            if params.get("filePath") != desired_file_path:
                params["filePath"] = desired_file_path
                changed_nodes.append(node_name)

        elif node_name == "Ollama Bericht" and node_type == "n8n-nodes-base.httpRequest":
            if params.get("jsonBody") != ollama_json_body:
                params["jsonBody"] = ollama_json_body
                changed_nodes.append(node_name)

        elif node_name == "Respond to Webhook" and node_type == "n8n-nodes-base.respondToWebhook":
            desired_response = "={{ { success: true, input_datei: $('Webhook').item.json.body.dateipfad, transkript_datei: $('Whisper Transkription').item.json.transkript_datei, bericht: ($json.response || $json), language: ($('Webhook').item.json.body.language || 'Deutsch'), output_format: ($('Webhook').item.json.body.output_format || 'PDF') } }}"
            if params.get("respondWith") != "json":
                params["respondWith"] = "json"
                changed_nodes.append(node_name)
            if params.get("responseBody") != desired_response:
                params["responseBody"] = desired_response
                changed_nodes.append(node_name)

    return workflow_payload, changed_nodes


def resolve_shared_path(path_value: str) -> str:
    if path_value.startswith("/data/shared/"):
        relative = path_value.removeprefix("/data/shared/")
        return str(project_root / "data" / relative)
    return path_value


def load_workflow_configs() -> list[dict]:
    workflows_dir = project_root / "workflows"
    workflows = []

    if not workflows_dir.exists():
        return workflows

    for json_file in workflows_dir.glob("*.json"):
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                workflows.append(json.load(f))
        except Exception as e:
            print(f"Fehler beim Laden von Workflow-Config {json_file}: {e}")

    return workflows


@app.get("/")
async def root():
    return {"message": "ZyquraFlow API", "status": "running"}


@app.get("/api/plugins")
async def get_plugins():
    plugins = plugin_loader.load_all_plugins()
    return {"plugins": plugins}


@app.get("/api/plugins/{plugin_id}")
async def get_plugin(plugin_id: str):
    plugins = plugin_loader.load_all_plugins()
    plugin = next((p for p in plugins if p["id"] == plugin_id), None)
    if not plugin:
        return JSONResponse(status_code=404, content={"error": "Plugin nicht gefunden"})
    return plugin


@app.get("/api/workflows/configs")
async def get_workflow_configs():
    workflows = load_workflow_configs()
    return {"workflows": workflows}


@app.post("/api/workflows/execute")
async def execute_workflow(request: dict):
    workflow_id = request.get("workflow_id")
    params = request.get("params", {})
    
    if not workflow_id:
        return JSONResponse(status_code=400, content={"error": "workflow_id erforderlich"})
    
    result = await workflow_engine.execute(workflow_id, params)
    return result


@app.post("/api/files/upload")
async def upload_files(files: list[UploadFile] = File(...)):
    if not files:
        return JSONResponse(status_code=400, content={"error": "Keine Dateien hochgeladen"})

    input_dir = project_root / "data" / "eingang"
    input_dir.mkdir(parents=True, exist_ok=True)

    uploaded_files = []

    for uploaded in files:
        original_name = Path(uploaded.filename or "upload.bin").name
        base_name = Path(original_name).stem
        extension = Path(original_name).suffix
        target_name = f"{base_name}_{uuid4().hex[:8]}{extension}"
        target_path = input_dir / target_name

        file_bytes = await uploaded.read()
        with open(target_path, "wb") as f:
            f.write(file_bytes)

        uploaded_files.append(
            {
                "original_name": original_name,
                "stored_name": target_name,
                "shared_path": f"/data/shared/eingang/{target_name}",
            }
        )

    return {"files": uploaded_files}


@app.post("/api/workflows/sync/transkription")
async def sync_transcription_workflow(request: dict):
    api_url = request.get("api_url", "http://localhost:5678").rstrip("/")
    api_key = request.get("api_key") or os.getenv("N8N_API_KEY") or read_local_n8n_api_key()
    workflow_name = request.get("workflow_name", "Audio Transkription")

    if not api_key:
        return JSONResponse(
            status_code=400,
            content={"error": "N8N API Key fehlt. Setze N8N_API_KEY oder hinterlege ihn in Zugangsdaten.md."},
        )

    headers = {"X-N8N-API-KEY": api_key, "Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            list_response = await client.get(
                f"{api_url}/api/v1/workflows",
                headers=headers,
                params={"limit": 100},
            )
            list_response.raise_for_status()
            workflows = list_response.json().get("data", [])

            target = next((wf for wf in workflows if wf.get("name") == workflow_name), None)
            if not target:
                return JSONResponse(status_code=404, content={"error": f"Workflow nicht gefunden: {workflow_name}"})

            workflow_id = target.get("id")
            detail_response = await client.get(f"{api_url}/api/v1/workflows/{workflow_id}", headers=headers)
            detail_response.raise_for_status()
            workflow_payload = detail_response.json()

            patched_payload, changed_nodes = patch_transcription_workflow_nodes(workflow_payload)

            if not changed_nodes:
                return {
                    "success": True,
                    "updated": False,
                    "workflow_id": workflow_id,
                    "changed_nodes": [],
                }

            update_payload = {
                "name": patched_payload.get("name"),
                "nodes": patched_payload.get("nodes", []),
                "connections": patched_payload.get("connections", {}),
                "settings": {},
            }

            update_response = await client.put(
                f"{api_url}/api/v1/workflows/{workflow_id}",
                headers=headers,
                json=update_payload,
            )
            update_response.raise_for_status()

            return {
                "success": True,
                "updated": True,
                "workflow_id": workflow_id,
                "changed_nodes": changed_nodes,
            }
    except httpx.HTTPStatusError as exc:
        return JSONResponse(
            status_code=502,
            content={
                "success": False,
                "error": f"n8n API Fehler: {exc.response.status_code}",
                "details": exc.response.text,
            },
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": f"Sync fehlgeschlagen: {str(exc)}"},
        )


@app.get("/api/files/read")
async def read_shared_file(path: str = Query(...)):
    if not path.startswith("/data/shared/"):
        return JSONResponse(status_code=400, content={"error": "Ungültiger Pfad"})

    resolved_path = Path(resolve_shared_path(path)).resolve()
    data_root = (project_root / "data").resolve()

    if data_root not in resolved_path.parents and resolved_path != data_root:
        return JSONResponse(status_code=400, content={"error": "Pfad außerhalb von data ist nicht erlaubt"})

    if not resolved_path.exists() or not resolved_path.is_file():
        return JSONResponse(status_code=404, content={"error": "Datei nicht gefunden"})

    return FileResponse(path=resolved_path, filename=resolved_path.name)


@app.post("/api/transcribe")
async def transcribe_audio(request: dict):
    dateipfad = request.get("dateipfad")
    modell = request.get("modell", "small")
    whisper_language = normalize_report_language(request.get("language"))

    if not dateipfad:
        return JSONResponse(status_code=400, content={"error": "dateipfad erforderlich"})

    source_host_path = resolve_shared_path(dateipfad)
    output_dir_host = project_root / "data" / "berichte"
    output_dir_host.mkdir(parents=True, exist_ok=True)

    source = Path(source_host_path)
    if not source.exists():
        return JSONResponse(status_code=404, content={"error": f"Datei nicht gefunden: {dateipfad}"})

    command = [
        "/Users/steffenkraft/Library/Python/3.9/bin/whisper",
        str(source),
        "--model",
        modell,
        "--model_dir",
        "/Users/steffenkraft/.cache/whisper",
        "--language",
        whisper_language,
        "--output_format",
        "txt",
        "--output_dir",
        str(output_dir_host),
        "--device",
        "cpu",
    ]

    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as exc:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "Whisper Ausführung fehlgeschlagen",
                "stderr": exc.stderr,
            },
        )

    output_file_name = f"{source.stem}.txt"
    output_container_path = f"/data/shared/berichte/{output_file_name}"

    return {
        "success": True,
        "dateipfad": dateipfad,
        "modell": modell,
        "language": whisper_language,
        "transkript_datei": output_container_path,
        "stdout": result.stdout,
    }


@app.get("/api/extensions")
async def get_extensions():
    return {"extensions": []}


@app.post("/api/extensions/activate")
async def activate_extension(request: dict):
    extension_id = request.get("extension_id")
    return {"status": "activated", "extension_id": extension_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
