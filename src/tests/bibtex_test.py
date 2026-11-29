import unittest

from bibtex import generate_text

EXPECTED = """\
@article{CBH91,
    author = {Allan Collins and John Seely Brown and Ann Holum},
    title = {Cognitive apprenticeship: making thinking visible},
    journal = {American Educator},
    year = {1991},
    volume = {6}
}


@book{Martin09,
    author = {Martin, Robert},
    title = {Clean Code: A Handbook of Agile Software Craftsmanship},
    publisher = {Prentice Hall},
    year = {2008}
}

"""

REFERENCES = [
    {
        "citation_key": "CBH91",
        "cite_type": "article",
        "author": "Allan Collins and John Seely Brown and Ann Holum",
        "title": "Cognitive apprenticeship: making thinking visible",
        "journal": "American Educator",
        "year": 1991,
        "volume": "6",
        "number": None,
        "publisher": None,
    },
    {
        "citation_key": "Martin09",
        "cite_type": "book",
        "author": "Martin, Robert",
        "title": "Clean Code: A Handbook of Agile Software Craftsmanship",
        "year": 2008,
        "publisher": "Prentice Hall",
        "journal": None,
        "volume": None,
        "number": None,
    },
]


class TestBibtex(unittest.TestCase):
    def test_generated_bibtex_matches_expected(self):
        generated = generate_text(REFERENCES)

        self.assertEqual(generated, EXPECTED)
