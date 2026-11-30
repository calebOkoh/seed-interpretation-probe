"""Prompt registry tests: templates resolve exactly, and an unresolved placeholder is an error."""

import unittest

from sip import prompts


class Registry(unittest.TestCase):
    def test_every_prompt_file_is_loadable_and_hashed(self):
        names = prompts.names()
        self.assertIn("shared/00-shared-instruction", names)
        self.assertIn("shared/probe-interpretations", names)
        manifest = prompts.manifest()
        self.assertEqual(sorted(manifest), sorted(names))
        for name, digest in manifest.items():
            self.assertEqual(len(digest), 16, name)
            self.assertTrue(prompts.load(name).strip(), name)

    def test_render_resolves_placeholders_and_reports_provenance(self):
        text, provenance = prompts.render("shared/probe-interpretations", case_id="dev-01",
                                          seed_version="1.0.0", seed_text="Seed body.",
                                          templates="interval_overlap")
        self.assertIn("Case: dev-01 (seed version 1.0.0)", text)
        self.assertIn("Seed body.", text)
        self.assertNotIn("{case_id}", text)
        self.assertEqual(provenance["prompts"], ["shared/probe-interpretations"])

    def test_shared_instruction_is_prepended_when_asked(self):
        text, provenance = prompts.render("shared/probe-interpretations", with_shared_instruction=True,
                                          case_id="dev-01", seed_version="1.0.0",
                                          seed_text="Seed body.", templates="interval_overlap")
        self.assertTrue(text.startswith("# Shared instruction"))
        self.assertIn("Do not invent runs, data, citations", text)
        self.assertEqual(provenance["prompts"][0], "shared/00-shared-instruction")

    def test_missing_placeholder_value_raises(self):
        with self.assertRaises(KeyError):
            prompts.render("shared/probe-interpretations", case_id="dev-01")

    def test_unknown_prompt_raises(self):
        with self.assertRaises(FileNotFoundError):
            prompts.load("shared/does-not-exist")


if __name__ == "__main__":
    unittest.main()
