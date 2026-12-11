import tempfile
import unittest
from pathlib import Path
from cf_agent.testing import compare, equal_tokens, language_for, stress, check_samples, TestingError


def case(out="", status="OK"):
    return {"stdout": out, "stderr": "", "status": status, "elapsed_ms": 1, "returncode": 0}


class TestingTests(unittest.TestCase):
    def test_languages(self):
        self.assertEqual(language_for("Main.kt"), "kotlin")
        self.assertEqual(language_for("main.cpp"), "cpp")
        self.assertEqual(language_for("oracle.py"), "python")
        with self.assertRaises(TestingError):
            language_for("unknown.exe")

    def test_tokens(self):
        self.assertTrue(equal_tokens("1  2\n", "1\n2"))
        self.assertFalse(equal_tokens("1 2", "12"))

    def test_verdicts(self):
        self.assertEqual([x["verdict"] for x in compare([case("3"), case("4"), case(status="TLE"),
                         case(status="RE"), case(status="OLE")], ["3"]*5)],
                         ["PASS", "WA", "TLE", "RE", "OLE"])

    def test_samples_counterexample(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = check_samples("main.cpp", [{"input":"2 3\n","output":"5\n"}], tmp,
                                   runner=lambda *_: [case("6")])
            self.assertEqual(result[0]["verdict"], "WA")
            self.assertEqual((Path(tmp)/"sample-1"/"input.txt").read_text(), "2 3\n")

    def test_seed_and_counterexample(self):
        calls = []
        def runner(source, inputs, timeout):
            calls.append((source, inputs))
            return {"gen.py":[case("1 2\n"),case("3 4\n")],
                    "oracle.py":[case("3\n"),case("7\n")],
                    "Main.kt":[case("3\n"),case("6\n")]}[source]
        with tempfile.TemporaryDirectory() as tmp:
            results = stress("Main.kt", "oracle.py", "gen.py", 2, 42, tmp, runner=runner)
            self.assertEqual(calls[0][1], ["42\n","43\n"])
            self.assertEqual([r["verdict"] for r in results], ["PASS","WA"])
            self.assertEqual((Path(tmp)/"seed-43"/"expected.txt").read_text(), "7\n")

    def test_oracle_failure(self):
        def runner(source, *_):
            return [case("2 3\n")] if source == "gen.py" else [case(status="RE")]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(TestingError, "Oracle failed"):
                stress("main.cpp", "oracle.py", "gen.py", 1, 1, tmp, runner=runner)

    def test_generator_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(TestingError, "Generator failed"):
                stress("main.cpp", "oracle.py", "gen.py", 1, 1, tmp,
                       runner=lambda *_: [case(status="TLE")])

    def test_invalid_count(self):
        with self.assertRaises(TestingError):
            stress("main.cpp", "oracle.py", "gen.py", 201, 1, ".")
