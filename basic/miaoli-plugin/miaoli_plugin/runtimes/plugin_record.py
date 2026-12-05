from ..models	import PluginContext, PluginManifest

from dataclasses	import dataclass


@dataclass(frozen=True)
class PluginRecord:
	
	ctx		: PluginContext
	manifest: PluginManifest
