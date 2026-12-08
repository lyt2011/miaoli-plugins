from ..models	import PluginManifest

from pathlib	import Path
from typing		import Any, Dict, NamedTuple


class LoadingRecord(NamedTuple):
	
	root	: Path
	config	: Dict[str, Any]
	manifest: PluginManifest
