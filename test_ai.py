import json
import os
import threading
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from server import Handler, ThreadingHTTPServer


class Integration(unittest.TestCase):
    def test_ask(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        origin = f"http://127.0.0.1:{server.server_port}"
        context = {"question": "今天做什么", "tasks": [{"text": "写报告"}]}
        req = Request(origin + "/api/ask", json.dumps(context).encode(),
                      {"Origin": origin, "Content-Type": "application/json"})
        with patch.dict(os.environ, DEEPSEEK_API_KEY="", DEEPSEEK_MODEL=""):
            with self.assertRaises(HTTPError) as error:
                urlopen(req)
            self.assertEqual(error.exception.code, 503)
            os.environ["DEEPSEEK_API_KEY"] = "mock"
            with patch("server.urlopen") as upstream:
                upstream.return_value = BytesIO(b'{"choices":[{"message":{"content":"plan","reasoning_content":"private"}}]}')
                with urlopen(req) as response:
                    self.assertEqual(json.load(response), {"answer": "plan"})
                sent = upstream.call_args.args[0]
                self.assertEqual(sent.get_header("Authorization"), "Bearer mock")
                data = json.loads(sent.data)
                self.assertEqual(data["model"], "deepseek-flash")
                self.assertEqual(data["thinking"], {"type": "enabled"})
                self.assertEqual(data["reasoning_effort"], "high")
                self.assertFalse(data["stream"])
                self.assertEqual(json.loads(data["messages"][1]["content"]), context)
