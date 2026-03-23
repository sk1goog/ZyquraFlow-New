import subprocess
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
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


def resolve_shared_path(path_value: str) -> str:
    if path_value.startswith("/data/shared/"):
        relative = path_value.removeprefix("/data/shared/")
        return str(project_root / "data" / relative)
    return path_value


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


@app.post("/api/workflows/execute")
async def execute_workflow(request: dict):
    workflow_id = request.get("workflow_id")
    params = request.get("params", {})
    
    if not workflow_id:
        return JSONResponse(status_code=400, content={"error": "workflow_id erforderlich"})
    
    result = await workflow_engine.execute(workflow_id, params)
    return result


@app.post("/api/transcribe")
async def transcribe_audio(request: dict):
    dateipfad = request.get("dateipfad")
    modell = request.get("modell", "small")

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
        "de",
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
