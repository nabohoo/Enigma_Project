ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def caesar_encrypt(message, shift):
    result = []
    for ch in message.upper():
        if ch in ALPHABET:
            idx = (ALPHABET.index(ch) + shift) % 26
            result.append(ALPHABET[idx])
        else:
            result.append(ch)
    return "".join(result)


def caesar_decrypt(ciphertext, shift):
    return caesar_encrypt(ciphertext, -shift)


def substitute(message, cipher_alphabet):
    result = []
    for ch in message.upper():
        if ch in ALPHABET:
            idx = ALPHABET.index(ch)
            result.append(cipher_alphabet[idx])
        else:
            result.append(ch)
    return "".join(result)


def substitute_decrypt(ciphertext, cipher_alphabet):
    result = []
    for ch in ciphertext.upper():
        if ch in cipher_alphabet:
            idx = cipher_alphabet.index(ch)
            result.append(ALPHABET[idx])
        else:
            result.append(ch)
    return "".join(result)


def vigenere_encrypt(message, key):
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