import math
import unittest

from tfidf import TfidfVectorizer, cosine_similarity, rank_documents, tokenize


class TestTokenize(unittest.TestCase):
    def test_lowercases_and_drops_punctuation(self):
        self.assertEqual(
            tokenize("Kucing, MAKAN ikan!"), ["kucing", "makan", "ikan"]
        )

    def test_keeps_digits_inside_tokens(self):
        self.assertEqual(tokenize("kelas ti24a sesi 11"), ["kelas", "ti24a", "sesi", "11"])

    def test_stop_words_are_removed(self):
        self.assertEqual(
            tokenize("nasi dan ayam", stop_words={"dan"}), ["nasi", "ayam"]
        )


class TestIdf(unittest.TestCase):
    def setUp(self):
        # n = 3; df: kucing=2, makan=2, ikan=1, tidur=1, anjing=1
        self.vectorizer = TfidfVectorizer().fit(
            ["kucing makan ikan", "kucing tidur", "anjing makan"]
        )

    def test_vocabulary_is_sorted(self):
        self.assertEqual(
            self.vectorizer.vocabulary_,
            ["anjing", "ikan", "kucing", "makan", "tidur"],
        )

    def test_idf_matches_hand_calculation(self):
        idf = dict(zip(self.vectorizer.vocabulary_, self.vectorizer.idf_))
        # smoothed idf: ln((1 + n) / (1 + df)) + 1
        self.assertAlmostEqual(idf["kucing"], math.log(4 / 3) + 1.0)
        self.assertAlmostEqual(idf["ikan"], math.log(4 / 2) + 1.0)

    def test_rare_term_has_higher_idf_than_common_term(self):
        idf = dict(zip(self.vectorizer.vocabulary_, self.vectorizer.idf_))
        self.assertGreater(idf["anjing"], idf["makan"])

    def test_term_in_every_document_has_idf_one(self):
        vectorizer = TfidfVectorizer().fit(["sama beda", "sama lain"])
        idf = dict(zip(vectorizer.vocabulary_, vectorizer.idf_))
        self.assertAlmostEqual(idf["sama"], 1.0)


class TestTransform(unittest.TestCase):
    def setUp(self):
        self.documents = ["kucing makan ikan", "kucing tidur", "anjing makan"]
        self.vectorizer = TfidfVectorizer()
        self.vectors = self.vectorizer.fit_transform(self.documents)

    def test_rows_are_l2_normalised(self):
        for vector in self.vectors:
            norm = math.sqrt(sum(value * value for value in vector))
            self.assertAlmostEqual(norm, 1.0)

    def test_unknown_words_produce_zero_vector(self):
        vector = self.vectorizer.transform(["pizza keju mozzarella"])[0]
        self.assertEqual(vector, [0.0] * len(self.vectorizer.vocabulary_))

    def test_stop_words_never_enter_vocabulary(self):
        vectorizer = TfidfVectorizer(stop_words={"dan"}).fit(["nasi dan ayam"])
        self.assertNotIn("dan", vectorizer.vocabulary_)

    def test_sublinear_tf_dampens_repetition(self):
        # One document => every idf is 1.0, so the a:b ratio before
        # normalisation is exactly the tf ratio, and normalisation
        # cancels out of the ratio.
        vectorizer = TfidfVectorizer(sublinear_tf=True)
        vector = vectorizer.fit_transform(["a a a b"])[0]
        index = {term: i for i, term in enumerate(vectorizer.vocabulary_)}
        ratio = vector[index["a"]] / vector[index["b"]]
        self.assertAlmostEqual(ratio, 1.0 + math.log(3))
        self.assertLess(ratio, 3.0)  # linear tf would give exactly 3


class TestCosineAndRanking(unittest.TestCase):
    def test_identical_vectors_score_one(self):
        self.assertAlmostEqual(cosine_similarity([1.0, 2.0], [1.0, 2.0]), 1.0)

    def test_orthogonal_and_zero_vectors_score_zero(self):
        self.assertEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0)
        self.assertEqual(cosine_similarity([0.0, 0.0], [1.0, 1.0]), 0.0)

    def test_ranking_puts_most_relevant_document_first(self):
        documents = [
            "rendang sapi dimasak santan rempah",
            "sate ayam bumbu kacang pedas",
            "kopi tubruk air panas",
        ]
        vectorizer = TfidfVectorizer()
        vectors = vectorizer.fit_transform(documents)
        ranked = rank_documents(vectorizer, vectors, "ayam kacang", top_k=2)
        self.assertEqual(ranked[0][0], 1)
        self.assertGreater(ranked[0][1], ranked[1][1])


class TestErrors(unittest.TestCase):
    def test_fit_with_no_documents_raises(self):
        with self.assertRaises(ValueError):
            TfidfVectorizer().fit([])

    def test_fit_with_no_tokens_raises(self):
        with self.assertRaises(ValueError):
            TfidfVectorizer().fit(["!!!", "???"])

    def test_transform_before_fit_raises(self):
        with self.assertRaises(ValueError):
            TfidfVectorizer().transform(["kucing"])

    def test_cosine_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            cosine_similarity([1.0], [1.0, 2.0])


if __name__ == "__main__":
    unittest.main()
