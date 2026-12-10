import unittest

import pandas as pd

from python_algorithms import (
    benchmark_department_algorithms,
    count_open_by_department_apply,
    count_open_by_department_loop,
    count_open_by_department_vectorized,
)


class DepartmentAlgorithmTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(
            {
                "etat": ["OUVERT", " ouvert ", "FERME", None, "OUVERT", "OUVERT"],
                "libelle_departement": [
                    "Rhône",
                    "Rhône",
                    "Ain",
                    "Isère",
                    None,
                    " ",
                ],
            }
        )

    def test_all_approaches_return_the_same_counts(self):
        expected = {"Non renseigné": 2, "Rhône": 2}

        self.assertEqual(count_open_by_department_loop(self.frame), expected)
        self.assertEqual(count_open_by_department_apply(self.frame), expected)
        self.assertEqual(
            count_open_by_department_vectorized(self.frame), expected
        )

    def test_benchmark_confirms_equal_results(self):
        timings, counts, results_match = benchmark_department_algorithms(
            self.frame, repetitions=1
        )

        self.assertEqual(set(timings), {"Boucle Python", "Pandas apply", "Pandas vectorisé"})
        self.assertEqual(counts, {"Non renseigné": 2, "Rhône": 2})
        self.assertTrue(results_match)

    def test_benchmark_rejects_empty_data_and_invalid_repetitions(self):
        with self.assertRaisesRegex(ValueError, "Aucune ligne"):
            benchmark_department_algorithms(self.frame.iloc[0:0])
        with self.assertRaisesRegex(ValueError, "répétitions"):
            benchmark_department_algorithms(self.frame, repetitions=0)

    def test_algorithm_rejects_missing_columns(self):
        with self.assertRaisesRegex(ValueError, "libelle_departement"):
            count_open_by_department_vectorized(pd.DataFrame({"etat": ["OUVERT"]}))


if __name__ == "__main__":
    unittest.main()
