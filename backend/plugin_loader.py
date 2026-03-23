import json
import os
from pathlib import Path
from typing import List, Dict, Any


class PluginLoader:
    def __init__(self, plugins_dir: str = None):
        if plugins_dir is None:
            base_dir = Path(__file__).parent.parent
            plugins_dir = base_dir / "plugins" / "definitions"
        self.plugins_dir = Path(plugins_dir)
    
    def load_all_plugins(self) -> List[Dict[str, Any]]:
        plugins = []
        
        if not self.plugins_dir.exists():
            return plugins
        
        for json_file in self.plugins_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    plugin_data = json.load(f)
                    plugins.append(plugin_data)
            except Exception as e:
                print(f"Fehler beim Laden von {json_file}: {e}")
                continue
        
        return plugins
    
    def load_plugin(self, plugin_id: str) -> Dict[str, Any]:
        plugin_file = self.plugins_dir / f"{plugin_id}.json"
        
        if not plugin_file.exists():
            return None
        
        try:
            with open(plugin_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Fehler beim Laden von Plugin {plugin_id}: {e}")
            return None
