import unicodedata


def plain(text):
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(letter for letter in decomposed if not unicodedata.combining(letter))


def matches(text, name):
    words = plain(text).split()
    target = plain(name)
    return bool(words) and all(word in target for word in words)


def order(text, name):
    target = plain(name)
    return (not target.startswith(plain(text).strip()), target)
