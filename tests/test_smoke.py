import os, tempfile
from server.app import app

def test_health():
    with tempfile.TemporaryDirectory() as td:
        os.environ["KAEL_DATABASE"] = td + "/test.sqlite3"
        app.config["TESTING"] = True
        client = app.test_client()
        assert client.get("/health").json["status"] == "ok"
