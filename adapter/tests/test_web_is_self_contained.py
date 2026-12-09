"""The web image is built from the web folder ALONE (Dockerfile: COPY web/ …). A web file that imports from outside it
builds here and fails in the image — seen on 9 Dec 2026: a web test imported an adapter fixture, the local check passed and
the Docker build stopped. This test fails locally first."""
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[2] / "web"
IMPORT = re.compile(r"""(?:from|import)\s*\(?\s*['"]((?:\.\./)+[^'"]*)['"]""")


def test_no_web_source_file_imports_from_outside_the_web_folder():
    src = WEB / "src"
    if not src.is_dir():
        pytest.skip("the web sources are not in this checkout (inside the image)")
    bad = []
    for f in list(src.rglob("*.ts")) + list(src.rglob("*.tsx")):
        for m in IMPORT.finditer(f.read_text(encoding="utf-8")):
            target = (f.parent / m.group(1)).resolve()
            if WEB.resolve() not in target.parents and target != WEB.resolve():
                bad.append(f"{f.relative_to(WEB)} imports {m.group(1)}")
    assert not bad, bad
