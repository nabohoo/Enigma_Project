"""Student starter: simplified three-rotor Enigma I simulator.

All rotor ring settings are fixed at A. Implement TODOs 1-8; do not add
ring-setting controls. Only Python 3.10+ and its standard library are needed.
"""

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ROTOR_SPECS = {
    "I": ("EKMFLGDQVZNTOWYHXUSPAIBRCJ", "Q"),
    "II": ("AJDKSIRUXBLHWTMCQGZNPYFVOE", "E"),
    "III": ("BDFHJLCPRTXVZNYEIWGAKMUSQO", "V"),
}
REFLECTOR_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"


def _index(letter):
    """Return the zero-based index of one uppercase letter A-Z.

    >>> _index("A")
    0
    >>> _index("Z")
    25
    >>> _index("a")
    Traceback (most recent call last):
    ...
    ValueError: Expected one uppercase letter A-Z
    """
    if not isinstance(letter, str) or len(letter) != 1 or letter not in ALPHABET:
        raise ValueError("Expected one uppercase letter A-Z")
    return ord(letter) - ord("A")


def _permutation(wiring):
    """Validate a wiring string and convert it to a permutation of 0..25.

    >>> _permutation(ALPHABET)[:4]
    (0, 1, 2, 3)
    >>> _permutation(ROTOR_SPECS["I"][0])[:3]
    (4, 10, 12)
    >>> _permutation("A" * 26)
    Traceback (most recent call last):
    ...
    ValueError: Wiring must be a permutation of A-Z
    """
    if not isinstance(wiring, str) or len(wiring) != 26 or set(wiring) != set(ALPHABET):
        raise ValueError("Wiring must be a permutation of A-Z")
    return tuple(_index(letter) for letter in wiring)


class Plugboard:
    """Optional swaps at both ends of the Enigma electrical signal path."""

    def __init__(self, pairs=()):
        """Configure up to 10 nonoverlapping, unordered letter pairs.

        >>> board = Plugboard(("ba", "dc"))
        >>> board.pairs
        ('AB', 'CD')
        >>> Plugboard(("AB", "BC"))
        Traceback (most recent call last):
        ...
        ValueError: Plugboard letters must be distinct and unused
        """
        pair_list = list(pairs)
        if len(pair_list) > 10:
            raise ValueError("Plugboard supports at most 10 pairs")

        mapping = list(range(26))
        used = set()
        normalized_pairs = []

        for pair in pair_list:
            if not isinstance(pair, str) or len(pair) != 2:
                raise ValueError("Each plugboard pair must be a 2-letter string")
            a_char, b_char = pair[0].upper(), pair[1].upper()
            a_idx = _index(a_char)
            b_idx = _index(b_char)

            if a_idx == b_idx or a_idx in used or b_idx in used:
                raise ValueError("Plugboard letters must be distinct and unused")

            used.add(a_idx)
            used.add(b_idx)
            mapping[a_idx] = b_idx
            mapping[b_idx] = a_idx
            normalized_pairs.append("".join(sorted((a_char, b_char))))

        self._mapping = tuple(mapping)
        self._pairs = tuple(sorted(normalized_pairs))

    @property
    def pairs(self):
        """Return the configured pairs as a sorted, immutable tuple.

        >>> Plugboard(("DC", "BA")).pairs
        ('AB', 'CD')
        >>> Plugboard().pairs
        ()
        """
        return self._pairs

    def swap(self, signal):
        """Map one contact index (0..25) through the plugboard.

        >>> board = Plugboard(("AB",))
        >>> (board.swap(0), board.swap(1), board.swap(2))
        (1, 0, 2)
        """
        if not isinstance(signal, int) or isinstance(signal, bool) or not (0 <= signal < 26):
            raise ValueError("Signal must be an integer from 0 to 25")
        return self._mapping[signal]


class Rotor:
    """A wired substitution permutation that rotates between keypresses."""

    def __init__(self, name, wiring, notch, position="A"):
        """Create a rotor and compute the inverse permutation once.

        >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "D")
        >>> (rotor.name, rotor.position)
        ('I', 'D')
        """
        self._name = name
        self._forward = _permutation(wiring)
        inverse = [0] * 26
        for i, output in enumerate(self._forward):
            inverse[output] = i
        self._reverse = tuple(inverse)
        self._notch = _index(notch)
        self._position = 0
        self.position = position

    @property
    def name(self):
        """Read-only identifier of this rotor (e.g. I, II, or III).

        >>> Rotor("I", ROTOR_SPECS["I"][0], "Q").name
        'I'
        """
        return self._name

    @property
    def position(self):
        """Visible A-Z window letter; changing it changes the wiring offset.

        >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "b")
        >>> rotor.position
        'B'
        >>> rotor.position = "Z"
        >>> rotor.position
        'Z'
        >>> rotor.position = "?"
        Traceback (most recent call last):
        ...
        ValueError: Expected one uppercase letter A-Z
        """
        return ALPHABET[self._position]

    @position.setter
    def position(self, letter):
        """Set the window letter, accepting upper/lowercase input."""
        if not isinstance(letter, str) or len(letter) != 1:
            raise ValueError("Expected one uppercase letter A-Z")
        self._position = _index(letter.upper())

    @property
    def at_notch(self):
        """Whether the current window letter equals the turnover letter.

        >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "Q")
        >>> rotor.at_notch
        True
        >>> rotor.advance()
        >>> rotor.at_notch
        False
        """
        return self._position == self._notch

    def advance(self):
        """Rotate the window one letter forward (Z wraps around to A).

        >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "Z")
        >>> rotor.advance()
        >>> rotor.position
        'A'
        """
        self._position = (self._position + 1) % 26

    def forward(self, signal):
        """Traverse rotor wiring on the forward (right-to-left) trip.

        >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "A")
        >>> rotor.forward(0)  # A -> E at window A
        4
        >>> rotor.position = "B"
        >>> rotor.forward(0)  # A -> J at window B
        9
        """
        offset = self._position
        contact = (signal + offset) % 26
        return (self._forward[contact] - offset) % 26

    def backward(self, signal):
        """Traverse the same wires in reverse (left-to-right) direction.

        >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "A")
        >>> rotor.backward(4)  # E -> A at window A
        0
        >>> rotor.position = "B"
        >>> rotor.backward(rotor.forward(0))
        0
        """
        offset = self._position
        contact = (signal + offset) % 26
        return (self._reverse[contact] - offset) % 26


class Reflector:
    """A fixed reflector whose contacts are connected in disjoint pairs."""

    def __init__(self, wiring):
        """Validate the reflector's fixed 26-letter reciprocal wiring.

        >>> reflector = Reflector(REFLECTOR_B)
        >>> reflector.reflect(0)  # A -> Y (index 24)
        24
        >>> Reflector(ALPHABET)  # Invalid: contacts map to themselves
        Traceback (most recent call last):
        ...
        ValueError: Reflector must pair different contacts reciprocally
        """
        mapping = _permutation(wiring)
        for i in range(26):
            if mapping[i] == i or mapping[mapping[i]] != i:
                raise ValueError("Reflector must pair different contacts reciprocally")
        self._mapping = mapping

    def reflect(self, signal):
        """Return the contact paired with the integer ``signal`` index.

        >>> reflector = Reflector(REFLECTOR_B)
        >>> (reflector.reflect(0), reflector.reflect(24))
        (24, 0)
        """
        if not isinstance(signal, int) or isinstance(signal, bool) or not (0 <= signal < 26):
            raise ValueError("Signal must be an integer from 0 to 25")
        return self._mapping[signal]


class EnigmaMachine:
    """Combine three rotors, a reflector, and a plugboard into one machine."""

    def __init__(self, left, middle, right, reflector, plugboard):
        """Store machine parts in left-middle-right order.

        >>> machine = make_machine(positions="ADU")
        >>> machine.positions
        'ADU'
        """
        names = {left.name, middle.name, right.name}
        if len(names) != 3:
            raise ValueError("Machine rotors must be three distinct types")
        self._left = left
        self._middle = middle
        self._right = right
        self._reflector = reflector
        self._plugboard = plugboard

    @property
    def positions(self):
        """Read-only string of the three visible windows: left-middle-right.

        >>> make_machine(positions="BFX").positions
        'BFX'
        """
        return f"{self._left.position}{self._middle.position}{self._right.position}"

    def set_positions(self, letters):
        """Reset all rotor windows to the three letters supplied.

        >>> machine = make_machine()
        >>> machine.set_positions("adu")
        >>> machine.positions
        'ADU'
        >>> machine.set_positions("A?A")
        Traceback (most recent call last):
        ...
        ValueError: Expected one uppercase letter A-Z
        >>> machine.positions  # Invalid input must not change positions.
        'ADU'
        """
        if not isinstance(letters, str) or len(letters) != 3:
            raise ValueError("Positions must be a 3-letter string")
        normalized = letters.upper()
        for ch in normalized:
            _index(ch)

        self._left.position = normalized[0]
        self._middle.position = normalized[1]
        self._right.position = normalized[2]

    def _step_rotors(self):
        """Advance rotors before encrypting a letter, including double-step.

        >>> machine = make_machine(positions="ADU")
        >>> machine._step_rotors(); machine.positions
        'ADV'
        >>> machine._step_rotors(); machine.positions
        'AEW'
        >>> machine._step_rotors(); machine.positions
        'BFX'
        """
        middle_at_notch = self._middle.at_notch
        right_at_notch = self._right.at_notch

        if middle_at_notch:
            self._left.advance()
        if right_at_notch or middle_at_notch:
            self._middle.advance()
        self._right.advance()

    def encipher_letter(self, letter):
        """Encrypt one A-Z letter; uppercase input is not required.

        >>> machine = make_machine()
        >>> machine.encipher_letter("a")
        'B'
        >>> machine.positions  # Stepping happened first: AAA -> AAB.
        'AAB'
        """
        if not isinstance(letter, str) or len(letter) != 1:
            raise ValueError("Expected one uppercase letter A-Z")
        signal = _index(letter.upper())

        self._step_rotors()

        signal = self._plugboard.swap(signal)
        signal = self._right.forward(signal)
        signal = self._middle.forward(signal)
        signal = self._left.forward(signal)
        signal = self._reflector.reflect(signal)
        signal = self._left.backward(signal)
        signal = self._middle.backward(signal)
        signal = self._right.backward(signal)
        signal = self._plugboard.swap(signal)

        return ALPHABET[signal]

    def process_text(self, message):
        """Encrypt a full message and return uppercase letters only.

        >>> make_machine().process_text("AAAAA")
        'BDZGO'
        >>> make_machine().process_text("HELLO WORLD!")
        'ILBDAAMTAZ'
        >>> machine = make_machine()
        >>> machine.process_text("! 123")
        ''
        >>> machine.positions  # No letters: no stepping.
        'AAA'
        """
        output = []
        for ch in message:
            upper_ch = ch.upper()
            if upper_ch in ALPHABET:
                output.append(self.encipher_letter(upper_ch))
        return "".join(output)


def make_machine(positions="AAA", pairs=(), order=("I", "II", "III")):
    """Create a configured machine from historical I/II/III rotor wirings.

    >>> machine = make_machine("ADU", order=("I", "II", "III"))
    >>> machine.positions
    'ADU'
    >>> machine = make_machine(positions="aaa", pairs=("AB",))
    >>> machine.positions
    'AAA'
    """
    if not isinstance(order, (tuple, list)) or len(order) != 3 or len(set(order)) != 3:
        raise ValueError("Order must specify three distinct rotor names")
    if not isinstance(positions, str) or len(positions) != 3:
        raise ValueError("Starting windows must be three letters")
    positions = positions.upper()
    for letter in positions:
        _index(letter)
    rotors = []
    for name, letter in zip(order, positions):
        if name not in ROTOR_SPECS:
            raise ValueError(f"Unknown rotor: {name}")
        wiring, notch = ROTOR_SPECS[name]
        rotors.append(Rotor(name, wiring, notch, position=letter))
    return EnigmaMachine(*rotors, Reflector(REFLECTOR_B), Plugboard(pairs))


def main():
    """Run the interactive console demonstration."""
    print("Enigma I text simulator (simplified: all rings fixed at A)")
    positions = input("Starting windows [AAA]: ").strip().upper() or "AAA"
    pairs = input("Plugboard pairs (e.g. AB CD): ").strip().upper().split()
    try:
        machine = make_machine(positions=positions, pairs=pairs)
        message = input("Message: ")
        print("Output:", machine.process_text(message))
        print("Final windows:", machine.positions)
    except ValueError as error:
        print("Invalid configuration:", error)


if __name__ == "__main__":
    main()