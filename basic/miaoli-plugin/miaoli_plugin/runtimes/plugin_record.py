from ..models	import PluginSpec, PluginManifest

from dataclasses	import dataclass


@dataclass(frozen=True)
class PluginRecord:
	
	spec	: PluginSpec
	manifest: PluginManifest
