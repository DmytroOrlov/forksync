"""The controller decodes a complete declared region once, without repairing claims."""

import json
import unittest

from forksync.directed import results
from forksync.directed.state import canonical, digest, identity
from forksync.outcomes import Hold
from tests.support.directed_fixture import implement


def fenced(text):
    return "```json\n" + text + "\n```"


class ResultGrammar(unittest.TestCase):
    def setUp(self):
        self.value = dict(implement({"open_findings": []})[0], summary='Worked on λ. {"nested"}',
                          knowledge_proposals={"seams": "Owner moved."})
        self.body = json.dumps(self.value, ensure_ascii=False)
        self.old = {"role": "implement", "result_schema_version": "forksync-implement-result/1"}
        self.current = dict(self.old, representation_version="forksync-text/2")

    def test_exact_bytes_and_historical_compatibility(self):
        for newline in ("\n", "\r\n"):
            prose = f"Updated the {{owner}}. λ{newline}Tested.{newline} \t{newline}"
            body = json.dumps(self.value, ensure_ascii=False, indent=2).replace("\n", newline + newline)
            for form, prefix, suffix in (("standalone", " \t", newline),
                                         ("paragraph", prose + "\t", "  "),
                                         ("fenced", prose + "```json" + newline, newline + "```" + newline)):
                with self.subTest(form=form, newline=newline):
                    report = prefix + body + suffix
                    proof = {}
                    self.assertEqual(results.parse_result(report, self.current, set(), proof=proof), self.value)
                    self.assertEqual(proof["representation"], form)
                    self.assertEqual(proof["start_byte"], len(prefix.encode()))
                    self.assertEqual(report.encode()[proof["start_byte"]:proof["end_byte"]], body.encode())
                    self.assertEqual(proof["fragment_sha256"], digest(body.encode()))
        with self.assertRaises(Hold):
            results.parse_result("Diagnosis.\n\n" + self.body, self.old, set())
        self.assertEqual(results.parse_result(fenced(self.body), self.old, set()), self.value)

    def test_complete_unambiguous_decisions_only(self):
        positive = self.body
        negative = canonical(dict(self.value, status="hold", blockers=["blocked"]))
        for first, last in ((positive, negative), (negative, positive), (positive, positive)):
            for a in (first, fenced(first)):
                for b in (last, fenced(last)):
                    with self.subTest(a=a[:12], b=b[:12]), self.assertRaises(Hold):
                        results.parse_result(a + "\n\n" + b, self.current, set())
        self.assertEqual(results.parse_result(negative, self.current, set())["status"], "hold")
        self.assertEqual(results.parse_result(fenced(negative), self.current, set())["status"], "hold")

    def test_series_ownership_echo_is_input_only_and_dispatch_bound(self):
        previous = {"readme": 1, "shared": [1, 2]}
        manifest = dict(reference_series=["a", "b"], previous_owners_sha256=identity(previous))
        current = dict(self.current, manifest=manifest)
        ready = dict(self.value, owners={"readme": 2, "shared": [1, 2]})
        raw = canonical(dict(ready, previous_owners=previous))
        proof = {}
        self.assertEqual(results.parse_result(raw, current, set(), proof=proof), ready)
        self.assertEqual(proof["fragment_sha256"], digest(raw.encode()))
        self.assertEqual(proof["ignored_input_echo"], "previous_owners")
        for invalid in (
            {}, None, [], dict(previous, readme=True), dict(previous, readme=2),
            dict(previous, shared=[2, 1]),
        ):
            with self.subTest(echo=invalid), self.assertRaisesRegex(Hold, "previous_owners"):
                results.parse_result(canonical(dict(ready, previous_owners=invalid)), current, set())
        for case in (
            canonical(dict(self.value, previous_owners=previous)),
            canonical(dict(ready, previous_owners=previous, extra={})),
            canonical(dict(ready, previous_owners=previous, blockers=["unresolved"])),
            '{"previous_owners":{},' + raw[1:],
            canonical(dict(self.value, status="hold", blockers=["stop"])) + "\n\n" + raw,
        ):
            with self.subTest(case=case), self.assertRaises(Hold):
                results.parse_result(case, current, set())
        for older in (self.current, dict(self.current, manifest={"reference_series": ["a", "b"]})):
            with self.assertRaises(Hold):
                results.parse_result(raw, older, set())

    def test_competing_decision_is_independent_of_json_whitespace(self):
        negative = dict(self.value, status="hold", blockers=["blocked"])
        for space in ("", " ", "\r\n", "\n\n\t "):
            for first, last in ((self.value, negative), (negative, self.value)):
                prefix = "Decision: {" + space + canonical(first)[1:].replace('":', '"' + space + ':')
                for suffix in (canonical(last), fenced(canonical(last))):
                    with self.subTest(space=space, status=first["status"]), self.assertRaises(Hold):
                        results.parse_result(prefix + "\n\n" + suffix, self.current, set())

    def test_part_boundaries_only_disqualify_never_assemble_a_decision(self):
        body = canonical(dict(self.value, status="hold", blockers=["blocked"]))
        for space in ("", " ", "\r\n\t "):
            prefix = "Decision: {" + space + body[1:]
            for cut in range(1, len(prefix)):
                parts = [{"text": piece} for piece in (prefix[:cut], prefix[cut:], fenced(self.body))]
                with self.subTest(cut=cut, space=space), self.assertRaises(ValueError):
                    results.decision_text(parts)
        with self.assertRaises(ValueError):
            results.decision_text([{"text": "Decision: {"}, {"text": body[1:] + "\n\n" + self.body}])
        self.assertEqual(results.decision_text([{"text": "Note {example}"}, {"text": self.body}]), self.body)

    def test_malformed_incomplete_or_ambiguous(self):
        body = self.body
        for report in ("", "comment", "answer " + body, "answer\n" + body, body + " prose",
                       fenced(body) + "\nNext", body[:-1], "```json\n" + body,
                       '{status: "hold"}\n\n' + body, '{"x":\n\n' + body, '[\n\n' + body, "```json\n\n" + body,
                       body.replace('"Owner moved."', 'null, "seams": "text"'),
                       body.replace('"Owner moved."', "NaN"), body.replace('"Owner moved."', "Infinity"),
                       body.replace('"Owner moved."', '"\\ud800"'), body.replace('"blockers"', 'blockers'),
                       body.replace("[]", "[" * 3000 + "]" * 3000, 1),
                       canonical(dict(self.value, status="hold")), body + "\n" + body, body + "\n```"):
            with self.subTest(head=report[:25]), self.assertRaises(Hold):
                results.parse_result(report, self.current, set())

    def test_large_prose_and_ordinary_braces_are_not_decisions(self):
        prose = ("Use {curly} or an opening { in a string.\n" * 15000) + "\n"
        self.assertEqual(results.parse_result(prose + self.body, self.current, set()), self.value)
        with self.assertRaises(Hold):
            results.parse_result("x" * (4 * 1024 * 1024) + "\n\n" + self.body, self.current, set())
