#!/usr/bin/env python3

import csv
import time
from pathlib import Path
from typing import Dict, List, Optional

from .metrics import TS_FIELDNAMES


class CSVTimeSeriesExporter:
    def __init__(
        self, out_dir: Path | str, prefix: str, fieldnames: Optional[List[str]] = None
    ) -> None:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        self.fieldnames = (
            list(fieldnames) if fieldnames is not None else list(TS_FIELDNAMES)
        )
        date_str = time.strftime("%Y%m%d%H%M%S")
        self.file = (out_path / f"{prefix}_{date_str}.csv").open("a", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=self.fieldnames)
        if self.file.tell() == 0:
            self.writer.writeheader()

    def write(self, record: Dict) -> None:
        row = {k: record.get(k, None) for k in self.fieldnames}
        self.writer.writerow(row)
        self.file.flush()

    def close(self) -> None:
        try:
            self.file.close()
        except Exception:
            pass
