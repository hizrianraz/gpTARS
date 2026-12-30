import io
import json
from unittest.mock import patch

import voice

with patch("urllib.request.build_opener") as factory:
    f = factory.return_value.open
    f.return_value = io.BytesIO(b'{"choices":[{"message":{"content":"ok"}}]}')
    assert voice.complete("Hello") == "ok"
    req = f.call_args.args[0]
    assert req.full_url == "http://127.0.0.1:8081/v1/chat/completions"
    assert "tools" not in json.loads(req.data)
    for args in [
        ("",),
        ("x" * 3001,),
        ("image", b"", "studio"),
        ("pic", b"bad", "studio"),
        ("pic", b"\xff\xd8", "pi"),
    ]:
        try:
            voice.complete(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("input accepted")
    assert f.call_count == 1
    f.return_value = io.BytesIO(b'{"choices":[{"message":{"content":"ok"}}]}')
    assert voice.complete("describe", b"\xff\xd8abc", "studio", "id") == "ok"
    req = f.call_args.args[0]
    assert ":8082/" in req.full_url and b"image_url" in req.data
    for content in ("", "<think>hidden", "\x00"):
        body = {"choices": [{"message": {"content": content}}]}
        f.return_value = io.BytesIO(json.dumps(body).encode())
        try:
            voice.complete("Hello")
        except ValueError:
            pass
        else:
            raise AssertionError("unusable reply accepted")
print("Voice request mocks passed")
