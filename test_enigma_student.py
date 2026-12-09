import unittest
from enigma import Plugboard, Rotor, Reflector, EnigmaMachine, make_machine, ROTOR_SPECS, REFLECTOR_B


class TestStudentEnigma(unittest.TestCase):

    def test_invalid_plugboard_pairs(self):
        # Overlapping letters, same-letter pairs, or more than 10 pairs should raise ValueError
        with self.assertRaises(ValueError):
            Plugboard(("AB", "BC"))
        with self.assertRaises(ValueError):
            Plugboard(("AA",))
        with self.assertRaises(ValueError):
            Plugboard(("AB", "CD", "EF", "GH", "IJ", "KL", "MN", "OP", "QR", "ST", "UV"))

    def test_rotor_position_validation_and_wrap(self):
        rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "Z")
        self.assertEqual(rotor.position, "Z")
        rotor.advance()
        self.assertEqual(rotor.position, "A")

        with self.assertRaises(ValueError):
            rotor.position = "1"
        with self.assertRaises(ValueError):
            rotor.position = "AB"

    def test_set_positions_atomic_reset(self):
        # If invalid positions are given, the machine should not partially change
        machine = make_machine(positions="XYZ")
        with self.assertRaises(ValueError):
            machine.set_positions("A?B")
        self.assertEqual(machine.positions, "XYZ")

        machine.set_positions("abc")
        self.assertEqual(machine.positions, "ABC")

    def test_nonletters_ignored_and_no_stepping(self):
        machine = make_machine(positions="AAA")
        result = machine.process_text("12345 !@#$%   ")
        self.assertEqual(result, "")
        self.assertEqual(machine.positions, "AAA")

        # Mixed text should match pure letters
        m1 = make_machine(positions="AAA")
        m2 = make_machine(positions="AAA")
        self.assertEqual(m1.process_text("Hello, World! 2026"), m2.process_text("HELLOWORLD"))

    def test_double_step_custom_order(self):
        # Using rotors III - II - I (notches V, E, Q). Start at A - D - P
        machine = make_machine(positions="ADP", order=("III", "II", "I"))
        machine.encipher_letter("A")
        self.assertEqual(machine.positions, "ADQ")  # Right hits notch Q
        machine.encipher_letter("A")
        self.assertEqual(machine.positions, "AER")  # Middle steps to notch E
        machine.encipher_letter("A")
        self.assertEqual(machine.positions, "BFS")  # Double-step: left and middle both step

    def test_reflector_invalid_wiring(self):
        # A letter mapping to itself should fail
        bad_reflector = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        with self.assertRaises(ValueError):
            Reflector(bad_reflector)

    def test_long_round_trip_with_plugboard(self):
        settings = dict(positions="MCK", pairs=("AB", "CD", "EF", "GH", "IJ"), order=("II", "I", "III"))
        secret = "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG"
        encrypted = make_machine(**settings).process_text(secret)
        decrypted = make_machine(**settings).process_text(encrypted)
        self.assertEqual(decrypted, "THEQUICKBROWNFOXJUMPSOVERTHELAZYDOG")


if __name__ == "__main__":
    unittest.main()