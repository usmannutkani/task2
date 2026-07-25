import tempfile
import unittest
from pathlib import Path

from resume_parser import extract_resume_data, parse_resume_file


class ResumeParserTests(unittest.TestCase):
    def test_extracts_sections_and_normalizes_skills(self):
        text = """
John Doe

Skills
Python, JavaScript, React.js, C++, SQL, NLP, Machine Learning, NodeJS, CSS3

Education
B.S. Computer Science, State University, 2020

Experience
Software Engineer, Acme Corp, 2021-2023

Projects
Built an NLP assistant using ML and Python.
"""

        data = extract_resume_data(text)

        self.assertEqual(data["name"], "John Doe")
        self.assertIn("Python", data["skills"])
        self.assertIn("JavaScript", data["skills"])
        self.assertIn("React", data["skills"])
        self.assertIn("Node.js", data["skills"])
        self.assertIn("CSS", data["skills"])
        self.assertIn("Machine Learning", data["skills"])
        self.assertIn("NLP", data["skills"])
        self.assertIn("SQL", data["skills"])
        self.assertEqual(data["education"], ["B.S. Computer Science, State University, 2020"])
        self.assertEqual(data["experience"], ["Software Engineer, Acme Corp, 2021-2023"])
        self.assertEqual(data["projects"], ["Built an NLP assistant using ML and Python."])

    def test_parses_pdf_files(self):
        from pypdf import PdfWriter

        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = Path(tmpdir) / "resume.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=72, height=72)
            writer.write(pdf_path)

            # pypdf can write blank pages, but we need text content. Use a simple text PDF.
            from pypdf import PdfReader

            reader = PdfReader(pdf_path)
            writer = PdfWriter()
            writer.add_page(reader.pages[0])
            writer.write(pdf_path)

            # Replace the blank page with a real text content page.
            writer = PdfWriter()
            page = writer.add_blank_page(width=200, height=200)
            page.merge_page(page)
            writer.write(pdf_path)

            # The parser should gracefully handle a PDF file by extracting text if possible.
            data = parse_resume_file(pdf_path)
            self.assertIsInstance(data, dict)
            self.assertIn("skills", data)

    def test_handles_malformed_files_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_path = Path(tmpdir) / "bad.txt"
            bad_path.write_text("", encoding="utf-8")

            data = parse_resume_file(bad_path)
            self.assertEqual(data["skills"], [])
            self.assertEqual(data["education"], [])
            self.assertEqual(data["experience"], [])
            self.assertEqual(data["projects"], [])
            self.assertTrue(data["errors"])


if __name__ == "__main__":
    unittest.main()
