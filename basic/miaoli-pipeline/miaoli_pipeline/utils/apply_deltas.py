"""把增量交给通道折叠，得到新的值。"""

from langgraph._internal._typing	import MISSING
from langgraph.channels.base		import BaseChannel
from langgraph.errors				import EmptyChannelError

from contextlib	import suppress
from typing		import Any, Sequence


def apply_deltas(channel: BaseChannel, base: Any, deltas: Sequence[Any]) -> Any:
	
	new = channel.from_checkpoint(base)
	new.update(deltas)
	
	with suppress(EmptyChannelError):
		return new.get()
	
	return MISSING
