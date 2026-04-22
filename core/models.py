from dataclasses import dataclass

@dataclass
class QueueItem:
    input_path: str
    output_path: str
    status: str = "Queued"
    progress: float = 0.0
