"""Offline tests for the constrained Responses adapter. No credentials required."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from adapters import gpt_responses as api
from evaluation.submission import read_run


class ResponsesTests(unittest.TestCase):
    def test_request_contract(self):
        for track, ids, valid, invalid in (
            ("a", [0, 1], ["0", "1", "NONE"], ["2", "01", "none"]),
            ("b1", [1, 2], ['{"1":0,"2":100}', '{"1":10,"2":9}'],
             ['{"2":0,"1":1}', '{"1":101,"2":0}', '{"1":0}', '{"1":00,"2":0}']),
        ):
            req = api.payload("example", track, "unchanged\n原文", ids)
            tool = req.pop("tools")
            self.assertEqual(req, dict(model="example", input="unchanged\n原文",
                                      reasoning={"effort": "low"}, max_output_tokens=4096,
                                      parallel_tool_calls=False, store=False,
                                      tool_choice=dict(type="custom", name="answer")))
            self.assertEqual(len(tool), 1)
            fmt = tool[0].pop("format")
            self.assertEqual(tool[0], req["tool_choice"])
            regex = fmt.pop("definition")
            self.assertEqual(fmt, dict(type="grammar", syntax="regex"))
            for text in valid:
                self.assertIsNotNone(re.fullmatch(regex, text))
            for text in invalid:
                self.assertIsNone(re.fullmatch(regex, text))
        with self.assertRaises(ValueError):
            api.payload("example", "b1", "text", [0, 1])

    def test_finish_and_identity(self):
        call = dict(type="custom_tool_call", name="answer", input="1")
        data = dict(status="completed", model="example", output=[call])
        self.assertEqual(api.parse_response(data, "example"), ("1", "stop"))
        with self.assertRaises(RuntimeError):
            api.parse_response(data, "other")
        data.update(status="incomplete", incomplete_details={"reason": "max_output_tokens"})
        self.assertEqual(api.parse_response(data, "example"), ("1", "length"))
        data["output"] = []
        self.assertEqual(api.parse_response(data, "example"), ("", "length"))

    @patch.dict(api.os.environ, {"OPENAI_BASE_URL": "https://example.invalid/v1/",
                                "OPENAI_API_KEY": "fixture"}, clear=True)
    @patch.object(api.time, "sleep")
    @patch.object(api.http.client, "HTTPSConnection")
    def test_http(self, https, sleep):
        conn = https.return_value
        response = conn.getresponse.return_value
        response.status = 429
        response.getheader.return_value = "5"
        conn.getresponse.side_effect = [response, self.success()]
        self.assertEqual(api.generate("m", "a", "case", [0, 1]), ("NONE", "stop"))
        sleep.assert_called_once_with(5)
        self.assertEqual(conn.request.call_count, 2)
        method, path, body, headers = conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/responses"))
        self.assertEqual(json.loads(body), api.payload("m", "a", "case", [0, 1]))
        self.assertEqual(headers["Authorization"], "Bearer fixture")
        self.assertEqual(conn.close.call_count, 2)
        response.status = 307
        conn.getresponse.side_effect = [response]
        with self.assertRaisesRegex(RuntimeError, "HTTP 307"):
            api.generate("m", "a", "case", [0, 1])
        del api.os.environ["OPENAI_API_KEY"]
        with self.assertRaises(ValueError):
            api.generate("m", "a", "case", [0, 1])
        self.assertEqual(conn.request.call_count, 3)

    @staticmethod
    def success():
        call = dict(type="custom_tool_call", name="answer", input="NONE")
        response = io.BytesIO(json.dumps(dict(model="m", status="completed", output=[call])).encode())
        response.status = 200
        return response

    @patch.object(api, "generate")
    def test_resume(self, generate):
        tasks = {"a": {"x": ("a", [0, 1])}, "b1": {"y": ("b", [1, 2])}}
        args = argparse.Namespace(model="m", split="test", limit=1, workers=1, execute=False)
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            out = Path(tmp) / "run"
            api.run(args, tasks, out)
            self.assertFalse(out.exists())
            generate.assert_not_called()
            args.execute = True
            generate.side_effect = [("", "length"), ('{"1":0,"2":100}', "stop")]
            api.run(args, tasks, out)
            self.assertEqual(generate.call_count, 1)
            api.run(args, tasks, out)
            api.run(args, tasks, out)
            self.assertEqual(generate.call_count, 2)
            for t in tasks:
                identity, rows = read_run(out / (t + ".jsonl"), tasks[t], t)
                self.assertEqual(identity, ("m", "constrained"))
                if t == "a":
                    self.assertEqual(rows["x"]["finish_reason"], "length")
            args.model = "other"
            with self.assertRaisesRegex(ValueError, "configuration"):
                api.run(args, tasks, out)
            args.model = "m"
            path = out / "a.jsonl"
            path.write_bytes(path.read_bytes() * 2)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                api.run(args, tasks, out)

    def test_frozen_jobs(self):
        for split, count in (("validation", 512), ("test", 538), ("train", 1920)):
            for jobs in api.load_tasks(split).values():
                self.assertEqual(len(jobs), count)
        if (api.ROOT / "mederr525/local/jobs").exists():
            for jobs in api.load_tasks("new525").values():
                self.assertEqual(len(jobs), 1050)
