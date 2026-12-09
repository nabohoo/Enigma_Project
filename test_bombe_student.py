import unittest
from itertools import product
from bombe_starter_simplified import crib_alignments, CribMenu, BombeSimulator, CandidateChecker
from enigma_starter_simplified import ALPHABET, make_machine


class TestBombeStudent(unittest.TestCase):

    def test_invalid_crib_and_menu_errors(self):
        with self.assertRaises(ValueError):
            BombeSimulator('ABCDEF', '1234 !@#')
        with self.assertRaises(ValueError):
            CribMenu('ABCDEF', '---', 0)

        self.assertEqual(crib_alignments('ABC', 'ABCDEF'), [])

        with self.assertRaises(ValueError):
            CribMenu('QAXD', 'AB', 1)

    def test_plugboard_contradiction_and_max_pairs(self):
        # Use a message with a closed menu cycle ('CRYPTOGRAPHYANDCODING' at ABC with AZ, BY, CM)
        plaintext = 'CRYPTOGRAPHYANDCODING'
        cipher = make_machine(positions='ABC', pairs=('AZ', 'BY', 'CM')).process_text(plaintext)
        attack = BombeSimulator(cipher, plaintext)
        menu = attack.menu(0)

        # 'C' is paired with 'M', so guessing 'C' is unplugged ('C' -> 'C') must cause a contradiction
        with self.assertRaises(ValueError):
            attack.propagate(menu, ('I', 'II', 'III'), 'ABC', 'C', 'C')

        # Setting max_pairs=2 must reject a setup that requires 3 plugboard pairs
        with self.assertRaises(ValueError):
            attack.propagate(menu, ('I', 'II', 'III'), 'ABC', 'C', 'M', max_pairs=2)

    def test_nonunique_candidates_short_crib(self):
        cipher = make_machine(positions='AAA').process_text('HELLO')
        attack = BombeSimulator(cipher, cipher[0])
        self.assertEqual(attack.alignments(), [1, 2, 3, 4])

        # Searching a 1-letter crib 'H' across 676 windows ('AAA'..'AZZ') yields ~26 false positives
        attack_valid = BombeSimulator(cipher, 'H')
        sample_windows = ['A' + b + c for b, c in product(ALPHABET, repeat=2)]
        matches = attack_valid.search_no_plugboard(
            orders=[('I', 'II', 'III')],
            offsets=[0],
            positions=sample_windows,
        )
        self.assertTrue(len(matches) > 1)
        self.assertIn((('I', 'II', 'III'), 'AAA', 0), matches)

    def test_partial_stop_vs_full_checker(self):
        full_pairs = ('AB', 'CD', 'EF', 'GH')
        plaintext = 'WEATHERREPORTTODAY'
        ciphertext = make_machine(positions='AAA', pairs=full_pairs).process_text(plaintext)

        checker = CandidateChecker(ciphertext, 'WEATHER', 0)
        partial_result = checker.check(('I', 'II', 'III'), 'AAA', ('AB',))
        self.assertNotEqual(partial_result['plaintext'], plaintext)


if __name__ == '__main__':
    unittest.main()