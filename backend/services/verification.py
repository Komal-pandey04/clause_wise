"""Human-review state. Held in memory only (bounded); no document text is stored."""
import threading
from collections import OrderedDict
from typing import Dict, Iterable

MAX_ANALYSES = 200


class ReviewStore:
    def __init__(self) -> None:
        self._data: "OrderedDict[str, Dict[str, str]]" = OrderedDict()
        self._lock = threading.Lock()

    def register(self, analysis_id: str, finding_ids: Iterable[str]) -> None:
        with self._lock:
            self._data[analysis_id] = {fid: "Pending Review" for fid in finding_ids}
            while len(self._data) > MAX_ANALYSES:
                self._data.popitem(last=False)

    def set_status(self, analysis_id: str, finding_id: str, status: str) -> bool:
        with self._lock:
            findings = self._data.get(analysis_id)
            if findings is None or finding_id not in findings:
                return False
            findings[finding_id] = status
            return True


store = ReviewStore()
