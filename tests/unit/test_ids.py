import unittest

from forksync.ids import (
    ENTITY_PREFIXES,
    ContentId,
    EntityId,
    IdentifierError,
    content_id,
    content_sha256,
    new_id,
    normalize_prefix,
    validate_id,
    validate_opaque_identity,
    validate_sha256,
)


class IdentifierTests(unittest.TestCase):
    def test_every_canonical_prefix_generates_valid_identity(self):
        for prefix in ENTITY_PREFIXES:
            value = new_id(prefix)
            self.assertTrue(value.startswith(f"{prefix}_"))
            self.assertEqual(validate_id(value, prefix), value)
            parsed = EntityId(prefix, value.split("_", 1)[1])
            self.assertEqual(str(parsed), value)

    def test_identifiers_are_unique(self):
        generated = {new_id("run") for _ in range(200)}
        self.assertEqual(len(generated), 200)

    def test_trailing_underscore_is_accepted_as_prefix_input(self):
        self.assertEqual(normalize_prefix("op_"), "op")
        self.assertTrue(new_id("op_").startswith("op_"))

    def test_unknown_prefix_is_rejected(self):
        with self.assertRaises(IdentifierError):
            new_id("bogus")
        with self.assertRaises(IdentifierError):
            validate_id("bogus_0123456789abcdef0123456789abcdef")

    def test_wrong_expected_prefix_is_rejected(self):
        value = new_id("prj")
        with self.assertRaises(IdentifierError):
            validate_id(value, "run")

    def test_malformed_identifiers_are_rejected(self):
        for value in ["", "prj_", "prj_xyz", "prj_0123", "PRJ_0123456789abcdef0123456789abcdef"]:
            with self.assertRaises(IdentifierError):
                validate_id(value)

    def test_entity_and_content_identity_are_distinct(self):
        entity = new_id("art")
        digest = content_sha256(b"evidence")
        self.assertNotIn(":", entity)
        self.assertNotEqual(entity, digest)
        self.assertEqual(ContentId(digest), content_id(b"evidence"))
        self.assertEqual(str(ContentId(digest)), f"sha256:{digest}")

    def test_content_identity_is_sha256(self):
        digest = content_sha256(b"abc")
        self.assertEqual(
            digest,
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )
        self.assertEqual(validate_sha256(digest), digest)

    def test_content_identity_rejects_wrong_algorithm_and_digest(self):
        with self.assertRaises(IdentifierError):
            ContentId("0" * 64, algorithm="md5")
        with self.assertRaises(IdentifierError):
            ContentId("not-a-digest")

    def test_opaque_external_identity_is_not_prefix_bound(self):
        self.assertEqual(validate_opaque_identity("ses_opaque-1"), "ses_opaque-1")
        for value in ["", " padded", "line\nbreak", "nul\x00byte"]:
            with self.assertRaises(IdentifierError):
                validate_opaque_identity(value)
