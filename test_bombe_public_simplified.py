"""Phase 2: simplified Bombe-inspired crib search (rings fixed at A).

Reuses the Phase 1 machine from enigma_starter_simplified.py. This is NOT a
faithful simulation of the electromechanical Bombe; a surviving partial stop is
only a necessary local consistency check, not proof of a full plugboard key.
"""
from itertools import permutations, product

from enigma_starter_simplified import make_machine

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALL_ORDERS = tuple(permutations(("I", "II", "III")))
MAX_PAIRS = 10


def normalize(text):
    """Uppercase and keep only the letters A-Z.

    >>> normalize("Hello, world!")
    'HELLOWORLD'
    >>> normalize("Wetter-Vorhersage 123")
    'WETTERVORHERSAGE'
    >>> normalize("123 !?")
    ''
    """
    return "".join(ch for ch in text.upper() if ch in ALPHABET)


def crib_alignments(ciphertext, crib):
    """Zero-based offsets where no crib letter equals the ciphertext letter.

    >>> crib_alignments("QAXD", "AB")
    [0, 2]
    >>> crib_alignments("AXYZ", "A")
    [1, 2, 3]
    >>> crib_alignments("ABC", "ABCDE")
    []
    >>> crib_alignments("QAXD", "")
    Traceback (most recent call last):
    ...
    ValueError: Crib must contain at least one letter A-Z
    """
    ciphertext, crib = normalize(ciphertext), normalize(crib)
    if not crib:
        raise ValueError("Crib must contain at least one letter A-Z")
    return [
        offset
        for offset in range(len(ciphertext) - len(crib) + 1)
        if all(ciphertext[offset + k] != crib[k] for k in range(len(crib)))
    ]


class CribMenu:
    """Immutable menu of (absolute index, plain letter, cipher letter) edges."""

    def __init__(self, ciphertext, crib, offset):
        """Build the menu for ``crib`` aligned at ``offset``.

        >>> menu = CribMenu("QAZB", "HI", 1)
        >>> menu.edges
        ((1, 'H', 'A'), (2, 'I', 'Z'))
        >>> CribMenu("QAZB", "HI", 3)
        Traceback (most recent call last):
        ...
        ValueError: Crib does not fit at this offset
        """
        ciphertext, crib = normalize(ciphertext), normalize(crib)
        if not crib:
            raise ValueError("Crib must contain at least one letter A-Z")
        if offset < 0 or offset + len(crib) > len(ciphertext):
            raise ValueError("Crib does not fit at this offset")
        self._crib = crib
        self._offset = offset
        self._edges = tuple(
            (offset + k, crib[k], ciphertext[offset + k]) for k in range(len(crib))
        )

    @property
    def crib(self):
        """The normalized crib.

        >>> CribMenu("QAZB", "hi", 1).crib
        'HI'
        """
        return self._crib

    @property
    def offset(self):
        """Zero-based crib offset.

        >>> CribMenu("QAZB", "HI", 1).offset
        1
        """
        return self._offset

    @property
    def edges(self):
        """Immutable tuple of (index, plain, cipher) edges.

        >>> CribMenu("QAZB", "HI", 1).edges[0]
        (1, 'H', 'A')
        """
        return self._edges

    def degrees(self):
        """Number of menu edges touching each letter (a new dict each call).

        >>> CribMenu("QAZB", "HI", 1).degrees()
        {'H': 1, 'A': 1, 'I': 1, 'Z': 1}
        >>> CribMenu("CDEE", "ABBA", 0).degrees()['B']
        2
        """
        counts = {}
        for _, plain, cipher in self._edges:
            counts[plain] = counts.get(plain, 0) + 1
            counts[cipher] = counts.get(cipher, 0) + 1
        return counts

    def suggested_test_letter(self):
        """Highest-degree letter; ties broken alphabetically.

        >>> CribMenu("QAZB", "HI", 1).suggested_test_letter()
        'A'
        >>> CribMenu("PBFOFEPATRCLANWUMDYLLECSCMBTU", "WETTERVORHERSAGE", 0).suggested_test_letter()
        'E'
        """
        degrees = self.degrees()
        return min(degrees, key=lambda letter: (-degrees[letter], letter))


def _assign(mapping, a, b):
    """Reciprocally assign S(a)=b and S(b)=a; return True if anything changed.

    >>> m = {}
    >>> _assign(m, "A", "B")
    True
    >>> sorted(m.items())
    [('A', 'B'), ('B', 'A')]
    >>> _assign(m, "B", "A")
    False
    >>> _assign(m, "A", "C")
    Traceback (most recent call last):
    ...
    ValueError: Plugboard conflict on A-C
    """
    if mapping.get(a, b) != b or mapping.get(b, a) != a:
        raise ValueError(f"Plugboard conflict on {a}-{b}")
    changed = a not in mapping or b not in mapping
    mapping[a] = b
    mapping[b] = a
    return changed


def _pair_count(mapping):
    """Number of nontrivial (two different letters) plugboard pairs.

    >>> _pair_count({"A": "B", "B": "A", "C": "C"})
    1
    >>> _pair_count({})
    0
    """
    return sum(1 for a, b in mapping.items() if a < b)


def _core_tables(order, windows, last_index):
    """Rotor-only permutations R_0..R_last_index (no plugboard).

    Table i is the machine's substitution when it enciphers message letter i
    (stepping already applied), as lists of 26 integers.

    >>> tables = _core_tables(("I", "II", "III"), "AAA", 2)
    >>> len(tables)
    3
    >>> all(t[t[x]] == x for t in tables for x in range(26))
    True
    >>> chr(tables[0][0] + 65)  # same as AAA first letter A -> B
    'B'
    """
    tables = []
    for i in range(last_index + 1):
        table = []
        for x in range(26):
            machine = make_machine(positions=windows, pairs=(), order=order)
            out = machine.process_text("A" * i + ALPHABET[x])[-1]
            table.append(ALPHABET.index(out))
        tables.append(table)
    return tables


def _propagate(menu, tables, test_letter, guess):
    """Core propagation using precomputed tables (see BombeSimulator.propagate)."""
    mapping = {}
    _assign(mapping, test_letter, guess)
    changed = True
    while changed:
        changed = False
        for index, plain, cipher in menu.edges:
            table = tables[index]
            for known, other in ((plain, cipher), (cipher, plain)):
                if known in mapping:
                    target = ALPHABET[table[ALPHABET.index(mapping[known])]]
                    if _assign(mapping, other, target):
                        changed = True
            if _pair_count(mapping) > MAX_PAIRS:
                raise ValueError("More than ten plugboard pairs")
    pairs = tuple(sorted(a + b for a, b in mapping.items() if a < b))
    fixed = tuple(sorted(a for a, b in mapping.items() if a == b))
    checked = sum(1 for _, p, c in menu.edges if p in mapping and c in mapping)
    return {
        "mapping": dict(mapping),
        "pairs": pairs,
        "fixed": fixed,
        "checked_edges": checked,
        "unresolved_edges": len(menu.edges) - checked,
    }


class BombeSimulator:
    """Owns a ciphertext and a crib and runs the simplified searches."""

    def __init__(self, ciphertext, crib):
        """
        >>> BombeSimulator("QAXD", "ab").crib
        'AB'
        """
        self._ciphertext = normalize(ciphertext)
        self._crib = normalize(crib)
        if not self._crib:
            raise ValueError("Crib must contain at least one letter A-Z")

    @property
    def ciphertext(self):
        """Normalized ciphertext.

        >>> BombeSimulator("qa xd", "AB").ciphertext
        'QAXD'
        """
        return self._ciphertext

    @property
    def crib(self):
        """Normalized crib."""
        return self._crib

    def alignments(self):
        """Offsets that pass the no-self-encryption filter.

        >>> BombeSimulator("QAXD", "AB").alignments()
        [0, 2]
        """
        return crib_alignments(self._ciphertext, self._crib)

    def menu(self, offset):
        """CribMenu for one offset.

        >>> BombeSimulator("QAZB", "HI").menu(1).edges
        ((1, 'H', 'A'), (2, 'I', 'Z'))
        """
        return CribMenu(self._ciphertext, self._crib, offset)

    def search_no_plugboard(self, orders=None, offsets=None, positions=None):
        """All (order, windows, offset) whose decrypted prefix matches the crib.

        >>> ct = make_machine(positions="ABC").process_text("HELLOWORLD")
        >>> BombeSimulator(ct, "HELLOWORLD").search_no_plugboard(
        ...     orders=[("I", "II", "III")], offsets=[0], positions=["AAA", "ABC", "ZZZ"])
        [(('I', 'II', 'III'), 'ABC', 0)]
        """
        orders = ALL_ORDERS if orders is None else [tuple(o) for o in orders]
        offsets = self.alignments() if offsets is None else list(offsets)
        if positions is None:
            positions = ("".join(p) for p in product(ALPHABET, repeat=3))
        positions = list(positions)
        matches = []
        for order in orders:
            for windows in positions:
                for offset in offsets:
                    end = offset + len(self._crib)
                    if end > len(self._ciphertext):
                        continue
                    machine = make_machine(positions=windows, pairs=(), order=order)
                    decoded = machine.process_text(self._ciphertext[:end])
                    if decoded[offset:] == self._crib:
                        matches.append((order, windows, offset))
        return matches

    def propagate(self, menu, order, windows, test_letter, guess):
        """Propagate S(test_letter)=guess through the menu.

        Raises ValueError on a conflict or more than ten pairs. Returns a dict
        with mapping, pairs, fixed, checked_edges and unresolved_edges.

        >>> sim = BombeSimulator("PBFOFEPATRCLANWUMDYLLECSCMBTU", "WETTERVORHERSAGE")
        >>> info = sim.propagate(sim.menu(0), ("I", "II", "III"), "PRA", "E", "N")
        >>> info["pairs"], info["checked_edges"], info["unresolved_edges"]
        (('AT', 'EN', 'RS'), 13, 3)
        >>> sim.propagate(sim.menu(0), ("I", "II", "III"), "AAA", "E", "N")  # doctest: +ELLIPSIS
        Traceback (most recent call last):
        ...
        ValueError: Plugboard conflict on ...
        """
        if test_letter not in ALPHABET or guess not in ALPHABET:
            raise ValueError("Letters must be A-Z")
        last = max(index for index, _, _ in menu.edges)
        tables = _core_tables(order, windows, last)
        return _propagate(menu, tables, test_letter, guess)

    def run_menu(self, menu, order, windows_list, test_letter=None):
        """Partial stops for each window and each partner of the test letter.

        >>> sim = BombeSimulator("PBFOFEPATRCLANWUMDYLLECSCMBTU", "WETTERVORHERSAGE")
        >>> stops = sim.run_menu(sim.menu(0), ("I", "II", "III"), ["AAA", "PRA", "ZZZ"])
        >>> [(s["positions"], s["guessed_partner"], s["pairs"]) for s in stops]
        [('PRA', 'N', ('AT', 'EN', 'RS'))]
        """
        if test_letter is None:
            test_letter = menu.suggested_test_letter()
        last = max(index for index, _, _ in menu.edges)
        stops = []
        for windows in windows_list:
            tables = _core_tables(order, windows, last)
            for guess in ALPHABET:
                try:
                    info = _propagate(menu, tables, test_letter, guess)
                except ValueError:
                    continue
                info.update(
                    order=tuple(order), positions=windows,
                    test_letter=test_letter, guessed_partner=guess,
                )
                stops.append(info)
        return stops


class CandidateChecker:
    """Verify a COMPLETE candidate (order, windows, full plugboard pairs)."""

    def __init__(self, ciphertext, crib, offset):
        """
        >>> CandidateChecker("QAXD", "ab", 0).offset
        0
        """
        self._ciphertext = normalize(ciphertext)
        self._crib = normalize(crib)
        self._offset = offset
        if not self._crib:
            raise ValueError("Crib must contain at least one letter A-Z")

    @property
    def offset(self):
        """Crib offset used for the check."""
        return self._offset

    def check(self, order, windows, pairs):
        """Decrypt everything with a fresh machine and test the crib.

        >>> ct = "PBFOFEPATRCLANWUMDYLLECSCMBTU"
        >>> res = CandidateChecker(ct, "WETTERVORHERSAGE", 0).check(
        ...     ("I", "II", "III"), "PRA", ("AT", "EN", "RS"))
        >>> res["matches_crib"], res["plaintext"]
        (True, 'WETTERVORHERSAGEFOLGTAMMORGEN')
        >>> CandidateChecker(ct, "WETTERVORHERSAGE", 0).check(
        ...     ("I", "II", "III"), "AAA", ())["matches_crib"]
        False
        """
        machine = make_machine(positions=windows, pairs=tuple(pairs), order=tuple(order))
        plaintext = machine.process_text(self._ciphertext)
        end = self._offset + len(self._crib)
        return {
            "matches_crib": plaintext[self._offset:end] == self._crib,
            "plaintext": plaintext,
            "order": tuple(order),
            "positions": windows,
            "pairs": tuple(pairs),
        }


def main():
    """Solve both classroom intercepts and print a short report."""
    crib = "WETTERVORHERSAGE"
    a = "CLLRHUOGSYSDBJNMEBPBEVSGHYBSB"
    b = "PBFOFEPATRCLANWUMDYLLECSCMBTU"
    order = ("I", "II", "III")
    sim_a = BombeSimulator(a, crib)
    print("Intercept A offsets:", sim_a.alignments())
    hits = sim_a.search_no_plugboard(orders=[order], offsets=[0])
    print("Intercept A matches:", hits)
    for o, w, off in hits:
        print("  plaintext:", CandidateChecker(a, crib, off).check(o, w, ())["plaintext"])
    sim_b = BombeSimulator(b, crib)
    stops = sim_b.run_menu(sim_b.menu(0), order, ["AAA", "PRA", "ZZZ"])
    for s in stops:
        print("Intercept B stop:", s["positions"], s["guessed_partner"], s["pairs"],
              "unresolved edges:", s["unresolved_edges"])
        res = CandidateChecker(b, crib, 0).check(order, s["positions"], s["pairs"])
        print("  check:", res["matches_crib"], res["plaintext"])


if __name__ == "__main__":
    main()
