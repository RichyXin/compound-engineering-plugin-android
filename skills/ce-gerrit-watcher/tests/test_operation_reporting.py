import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("operation_reporting", SCRIPTS / "operation_reporting.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class OperationReportingTest(unittest.TestCase):
    def test_finish_writes_report_and_event_log(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            reporter = MODULE.start_operation("test-operation", Path(temp_dir) / "history")
            reporter.event("query_started", query="status:open")
            reporter.finish("success", report_data={"rows": [{"number": 123, "subject": "Review me"}]}, row_count=2)

            report = json.loads(reporter.details_path.read_text(encoding="utf-8"))
            markdown = reporter.report_path.read_text(encoding="utf-8")
            log_lines = reporter.log_path.read_text(encoding="utf-8").splitlines()

            self.assertEqual("success", report["status"])
            self.assertEqual(2, report["summary"]["row_count"])
            self.assertTrue(report["startedAt"].endswith("+08:00"))
            self.assertTrue(report["finishedAt"].endswith("+08:00"))
            self.assertIn("# Gerrit Watcher 操作报告", markdown)
            self.assertIn("北京时间", markdown)
            self.assertIn("操作记录", markdown)
            self.assertIn("结果明细", markdown)
            self.assertIn("123", markdown)
            self.assertEqual(3, len(log_lines))
            self.assertEqual("operation_finished", json.loads(log_lines[-1])["event"])

    def test_finish_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            reporter = MODULE.start_operation("test-operation", Path(temp_dir) / "history")
            reporter.finish("failed", error="first")
            first_report = reporter.details_path.read_text(encoding="utf-8")
            reporter.finish("success", row_count=1)

            self.assertEqual(first_report, reporter.details_path.read_text(encoding="utf-8"))

    def test_error_event_contains_type_and_traceback(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            reporter = MODULE.start_operation("test-operation", Path(temp_dir) / "history")
            try:
                raise ValueError("bad input")
            except ValueError as error:
                reporter.error("input_failed", error, field="changes")
            reporter.finish("failed", error="bad input")

            report = json.loads(reporter.details_path.read_text(encoding="utf-8"))
            markdown = reporter.report_path.read_text(encoding="utf-8")
            event = next(item for item in report["events"] if item["event"] == "input_failed")

            self.assertEqual("ValueError", event["details"]["error_type"])
            self.assertIn("ValueError: bad input", event["details"]["traceback"])
            self.assertIn("状态：** 失败", markdown)
            self.assertIn("错误堆栈", markdown)
            self.assertGreaterEqual(report["summary"]["duration_ms"], 0)
            self.assertEqual(str(reporter.report_path), report["summary"]["report_path"])


if __name__ == "__main__":
    unittest.main()
