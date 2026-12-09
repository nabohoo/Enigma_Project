from __future__ import annotations

from collections import Counter
from itertools import permutations, product

from enigma_starter_simplified import (
    ALPHABET, ROTOR_SPECS, REFLECTOR_B,
    Rotor, Reflector, make_machine,
)


def normalize(text: str) -> str:
    if not isinstance(text, str):
        raise ValueError('Expected text')
    return ''.join(c for c in text.upper() if c in ALPHABET)


def crib_alignments(ciphertext: str, crib: str) -> list[int]:
    c_norm = normalize(ciphertext)
    p_norm = normalize(crib)
    if not p_norm or len(p_norm) > len(c_norm):
        return []

    valid_offsets = []
    for offset in range(len(c_norm) - len(p_norm) + 1):
        collision = False
        for j in range(len(p_norm)):
            if c_norm[offset + j] == p_norm[j]:
                collision = True
                break
        if not collision:
            valid_offsets.append(offset)
    return valid_offsets


class CribMenu:
    def __init__(self, ciphertext: str, crib: str, offset: int):
        self._ciphertext = normalize(ciphertext)
        self._crib = normalize(crib)
        if not self._crib:
            raise ValueError('Crib must contain letters')
        if not isinstance(offset, int) or offset not in crib_alignments(self._ciphertext, self._crib):
            raise ValueError('Offset out of bounds or self-encryption collision')
        self._offset = offset
        self._edges = tuple((offset + j, p, c)
                            for j, (p, c) in enumerate(zip(self._crib, self._ciphertext[offset:offset + len(self._crib)])))

    @property
    def offset(self) -> int:
        return self._offset

    @property
    def edges(self) -> tuple[tuple[int, str, str], ...]:
        return self._edges

    @property
    def crib(self) -> str:
        return self._crib

    def degrees(self) -> dict[str, int]:
        counts = Counter()
        for _, p, c in self._edges:
            counts[p] += 1
            counts[c] += 1
        return dict(sorted(counts.items()))

    def suggested_test_letter(self) -> str:
        deg = self.degrees()
        if not deg:
            raise ValueError('Menu has no edges')
        return min(deg.keys(), key=lambda ch: (-deg[ch], ch))


def _core_tables(order: tuple[str, str, str], positions: str, last_index: int) -> list[tuple[int, ...]]:
    if len(order) != 3 or len(positions) != 3 or last_index < 0:
        raise ValueError('Invalid arguments for _core_tables')

    rotors = []
    for name, pos in zip(order, positions.upper()):
        wiring, notch = ROTOR_SPECS[name]
        rotors.append(Rotor(name, wiring, notch, position=pos))

    left, middle, right = rotors
    reflector = Reflector(REFLECTOR_B)
    tables = []

    for _ in range(last_index + 1):
        mid_notch = middle.at_notch
        right_notch = right.at_notch

        if mid_notch:
            left.advance()
        if right_notch or mid_notch:
            middle.advance()
        right.advance()

        table = []
        for x in range(26):
            sig = right.forward(x)
            sig = middle.forward(sig)
            sig = left.forward(sig)
            sig = reflector.reflect(sig)
            sig = left.backward(sig)
            sig = middle.backward(sig)
            sig = right.backward(sig)
            table.append(sig)
        tables.append(tuple(table))

    return tables


def _assign(mapping: dict[str, str], a: str, b: str) -> bool:
    if mapping.get(a, b) != b or mapping.get(b, a) != a:
        raise ValueError('Contradictory plugboard assignment')
    changed = (a not in mapping or b not in mapping)
    mapping[a] = b
    mapping[b] = a
    return changed


def _pair_count(mapping: dict[str, str]) -> int:
    return sum(a < b for a, b in mapping.items())


class BombeSimulator:
    def __init__(self, ciphertext: str, crib: str):
        self._ciphertext = normalize(ciphertext)
        self._crib = normalize(crib)
        if not self._crib:
            raise ValueError('Crib must contain at least one letter')

    @property
    def ciphertext(self) -> str:
        return self._ciphertext

    @property
    def crib(self) -> str:
        return self._crib

    def alignments(self) -> list[int]:
        return crib_alignments(self._ciphertext, self._crib)

    def menu(self, offset: int) -> CribMenu:
        return CribMenu(self._ciphertext, self._crib, offset)

    def search_no_plugboard(self, orders=None, offsets=None, positions=None) -> list[tuple[tuple[str, str, str], str, int]]:
        allowed_orders = list(orders) if orders is not None else list(permutations(('I', 'II', 'III'), 3))
        valid_offsets = set(self.alignments())
        allowed_offsets = [o for o in offsets if o in valid_offsets] if offsets is not None else sorted(valid_offsets)
        allowed_positions = list(positions) if positions is not None else [''.join(p) for p in product(ALPHABET, repeat=3)]

        matches = []
        crib_len = len(self._crib)

        for order in allowed_orders:
            for win in allowed_positions:
                for offset in allowed_offsets:
                    machine = make_machine(positions=win, order=tuple(order), pairs=())
                    decoded = machine.process_text(self._ciphertext[:offset + crib_len])
                    if decoded[offset:] == self._crib:
                        matches.append((tuple(order), win, offset))
        return matches

    def propagate(self, menu: CribMenu, order: tuple[str, str, str], positions: str,
                  test_letter: str, guessed_partner: str, max_pairs: int = 10) -> dict:
        if not menu.edges:
            raise ValueError('Menu has no edges')

        test_letter = test_letter.upper()
        guessed_partner = guessed_partner.upper()
        if test_letter not in ALPHABET or guessed_partner not in ALPHABET:
            raise ValueError('Test letter and partner must be A-Z')

        last_idx = max(edge[0] for edge in menu.edges)
        tables = _core_tables(order, positions, last_idx)

        mapping: dict[str, str] = {}
        _assign(mapping, test_letter, guessed_partner)
        if _pair_count(mapping) > max_pairs:
            raise ValueError('Too many plugboard pairs')

        changed = True
        while changed:
            changed = False
            for idx, p, c in menu.edges:
                core = tables[idx]
                if p in mapping:
                    s_p = ord(mapping[p]) - 65
                    s_c = chr(core[s_p] + 65)
                    if _assign(mapping, c, s_c):
                        changed = True
                if c in mapping:
                    s_c = ord(mapping[c]) - 65
                    s_p = chr(core[s_c] + 65)
                    if _assign(mapping, p, s_p):
                        changed = True
                if _pair_count(mapping) > max_pairs:
                    raise ValueError('Too many plugboard pairs')

        checked_count = sum(1 for _, p, c in menu.edges if p in mapping and c in mapping)
        unresolved_count = len(menu.edges) - checked_count
        pairs = tuple(sorted(f'{a}{b}' for a, b in mapping.items() if a < b))
        fixed = tuple(sorted(a for a, b in mapping.items() if a == b))

        return {
            'order': tuple(order),
            'positions': positions.upper(),
            'offset': menu.offset,
            'test_letter': test_letter,
            'guessed_partner': guessed_partner,
            'mapping': dict(sorted(mapping.items())),
            'pairs': pairs,
            'fixed': fixed,
            'checked_edges': checked_count,
            'unresolved_edges': unresolved_count,
        }

    def run_menu(self, menu: CribMenu, order: tuple[str, str, str],
                 positions_to_try, test_letter: str | None = None,
                 partners: str = ALPHABET, max_pairs: int = 10) -> list[dict]:
        chosen_letter = test_letter.upper() if test_letter is not None else menu.suggested_test_letter()
        stops = []
        for win in positions_to_try:
            for partner in partners:
                try:
                    stop = self.propagate(menu, order, win, chosen_letter, partner, max_pairs=max_pairs)
                    stops.append(stop)
                except ValueError:
                    continue
        return stops


class CandidateChecker:
    def __init__(self, ciphertext: str, crib: str, offset: int):
        self.menu = CribMenu(ciphertext, crib, offset)
        self._ciphertext = normalize(ciphertext)

    def check(self, order: tuple[str, str, str], positions: str, pairs=()) -> dict:
        machine = make_machine(positions=positions, order=order, pairs=pairs)
        plaintext = machine.process_text(self._ciphertext)
        offset = self.menu.offset
        crib = self.menu.crib
        matches = (plaintext[offset:offset + len(crib)] == crib)
        return {
            'order': tuple(order),
            'positions': positions.upper(),
            'offset': offset,
            'pairs': tuple(pairs),
            'matches_crib': matches,
            'plaintext': plaintext,
        }


def main():
    ciphertext = 'CLLRHUOGSYSDBJNMEBPBEVSGHYBSB'
    attack = BombeSimulator(ciphertext, 'WETTERVORHERSAGE')
    print('Phase 2 classroom intercept (synthetic data)')
    print('Ciphertext:', ciphertext)
    print('Plausible alignments:', attack.alignments())
    print('Use search_no_plugboard to recover all matching rotor positions.')


if __name__ == '__main__':
    main()