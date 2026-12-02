import json
from pathlib import Path
from uuid import uuid4


def write_json(path: Path, data: dict):
    tmp = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    try:
        with tmp.open('x', encoding='utf-8') as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
            file.write('\n')
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
