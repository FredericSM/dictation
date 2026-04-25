from __future__ import annotations


class StdoutSink:
    def emit(self, text: str) -> None:
        print(text, flush=True)
