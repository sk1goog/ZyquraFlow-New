import httpx
from typing import Dict, Any


class WorkflowEngine:
    def __init__(self, n8n_url: str = "http://localhost:5678"):
        self.n8n_url = n8n_url
    
    async def execute(self, workflow_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
        webhook_url = f"{self.n8n_url}/webhook/{workflow_id}"
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(webhook_url, json=params)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            return {
                "success": False,
                "error": f"Workflow-Ausführung fehlgeschlagen: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Unerwarteter Fehler: {str(e)}"
            }
