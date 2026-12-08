set -eu
python3 -m venv corpus-env
corpus-env/bin/pip install pyarrow > corpus-install.log 2>&1
curl -fLsS --retry 4 https://huggingface.co/datasets/Salesforce/wikitext/resolve/main/wikitext-2-raw-v1/test-00000-of-00001.parquet -o test.parquet
corpus-env/bin/python - <<'PY'
from pathlib import Path
import pyarrow.parquet as pq
rows=pq.read_table('test.parquet',columns=['text']).column('text').to_pylist()
assert len(rows)==4358
Path('wiki.test.raw').write_text('\n'.join(rows))
PY
