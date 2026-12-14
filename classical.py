"""Part A: classical ciphers (Caesar, substitution, Vigenere)."""

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def caesar_encrypt(message, shift):
    """Shift each letter A-Z by `shift`; uppercase letters, keep non-letters.

    >>> caesar_encrypt("HELLO", 3)
    'KHOOR'
    >>> caesar_encrypt("Hello, World!", 3)
    'KHOOR, ZRUOG!'
    >>> caesar_encrypt("HELLO", 26)
    'HELLO'
    """
    result = []
    for ch in message.upper():
        if ch in ALPHABET:
            idx = (ALPHABET.index(ch) + shift) % 26
            result.append(ALPHABET[idx])
        else:
            result.append(ch)
    return "".join(result)


def caesar_decrypt(ciphertext, shift):
    """Undo caesar_encrypt.

    >>> caesar_decrypt("KHOOR", 3)
    'HELLO'
    >>> caesar_decrypt(caesar_encrypt("ATTACK AT DAWN", 11), 11)
    'ATTACK AT DAWN'
    """
    return caesar_encrypt(ciphertext, -shift)


def substitute(message, cipher_alphabet):
    """Replace ALPHABET[i] with cipher_alphabet[i].

    >>> substitute("HELLO", "QWERTYUIOPASDFGHJKLZXCVBNM")
    'ITSSG'
    >>> substitute("HI, YOU", "QWERTYUIOPASDFGHJKLZXCVBNM")
    'IO, NGX'
    """
    if sorted(cipher_alphabet) != list(ALPHABET):
        raise ValueError("cipher_alphabet must be a permutation of A-Z")
    result = []
    for ch in message.upper():
        if ch in ALPHABET:
            idx = ALPHABET.index(ch)
            result.append(cipher_alphabet[idx])
        else:
            result.append(ch)
    return "".join(result)


def substitute_decrypt(ciphertext, cipher_alphabet):
    """Undo substitute.

    >>> substitute_decrypt("ITSSG", "QWERTYUIOPASDFGHJKLZXCVBNM")
    'HELLO'
    >>> substitute("AB", "ABC")
    Traceback (most recent call last):
    ...
    ValueError: cipher_alphabet must be a permutation of A-Z
    """
    if sorted(cipher_alphabet) != list(ALPHABET):
        raise ValueError("cipher_alphabet must be a permutation of A-Z")
    result = []
    for ch in ciphertext.upper():
        if ch in cipher_alphabet:
            idx = cipher_alphabet.index(ch)
            result.append(ALPHABET[idx])
        else:
            result.append(ch)
    return "".join(result)


def vigenere_encrypt(message, key):
    """Encrypt with a repeating keyword; the key advances only on letters.

    >>> vigenere_encrypt("HELLO", "KEY")
    'RIJVS'
    >>> vigenere_encrypt("HE LLO", "KEY")
    'RI JVS'
    """
    result = []
    key = key.upper()
    key_idx = 0
    for ch in message.upper():
        if ch in ALPHABET:
            shift = ALPHABET.index(key[key_idx % len(key)])
            new_idx = (ALPHABET.index(ch) + shift) % 26
            result.append(ALPHABET[new_idx])
            key_idx += 1
        else:
            result.append(ch)
    return "".join(result)


def vigenere_decrypt(ciphertext, key):
    """Undo vigenere_encrypt.

    >>> vigenere_decrypt("RIJVS", "KEY")
    'HELLO'
    >>> vigenere_decrypt(vigenere_encrypt("ATTACK AT DAWN", "LEMON"), "LEMON")
    'ATTACK AT DAWN'
    """
    result = []
    key = key.upper()
    key_idx = 0
    for ch in ciphertext.upper():
        if ch in ALPHABET:
            shift = ALPHABET.index(key[key_idx % len(key)])
            new_idx = (ALPHABET.index(ch) - shift) % 26
            result.append(ALPHABET[new_idx])
            key_idx += 1
        else:
            result.append(ch)
    return "".join(result)


if __name__ == "__main__":
    import doctest
    doctest.testmod()