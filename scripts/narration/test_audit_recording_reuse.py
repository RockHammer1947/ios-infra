import json
import unittest

from audit_recording_reuse import assess
from package_reading import file_sha256
import test_batch_narration_qa as fixtures


class RetainedRecordingReuseTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.BatchNarrationQATests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.row = self.fixture.request["readings"][0]
        self.queue = self.root / "queue"

    def report(self, rows=()):
        return assess(self.fixture.source, {"readings": rows}, {"recordings": []}, self.queue, self.root)

    def test_current_exact_reading_is_counted_but_not_promoted(self):
        report = self.report([self.row, self.row])
        self.assertEqual(report["counts"], {"exact-cue-candidate": 1, "not-in-inventory": 971})
        self.assertEqual(report["distinctAttemptsChecked"], 1)
        self.assertEqual(report["newCurrentTextReadings"], [])
        self.assertFalse(report["productionReuseApproved"])
        self.assertFalse(report["readyForApp"])

    def test_only_complete_independent_and_receipt_bound_audits_extend_coverage(self):
        audit = self.queue / "job" / "attempt" / "artifacts" / "audit.json"
        audit.parent.mkdir(parents=True)
        sample = {"locale": "de-DE", "expected": "Wasser.", "expectedTextProvidedToASR": False,
                  "audio": self.row["audio"], "metadata": self.row["metadata"],
                  "transcriptFile": self.row["transcript"], "audioSHA256": file_sha256(self.row["audio"]),
                  "metadataSHA256": file_sha256(self.row["metadata"])}
        audit.write_text(json.dumps({"expectedTextProvidedToASR": False, "samples": [sample,
            {**sample, "expected": "Wasser"}, {**sample, "expectedTextProvidedToASR": True}]}))
        receipt = audit.parent.parent / "verified.json"
        receipt.write_text(json.dumps({"output_kind": "json", "output": str(audit), "sha": file_sha256(audit)}))
        report = self.report()
        self.assertEqual(len(report["newCurrentTextReadings"]), 1)
        self.assertEqual(report["auditDiscovery"], {"verifiedAuditReports": 1,
            "notOneExactCurrentReading": 1, "missingSampleProvenance": 1})
        audit.write_text(audit.read_text() + "\n")
        report = self.report()
        self.assertEqual(report["newCurrentTextReadings"], [])
        self.assertEqual(report["auditDiscovery"], {"wrongQueueReceipt": 1})
