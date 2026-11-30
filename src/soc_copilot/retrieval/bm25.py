import math
import re
import unicodedata
from collections import Counter

STOP = set(
    "a o as os de da do das dos e em no na nos nas para por que qual quais um uma the a an of in to is what o que ocorreu evento origem".split()
)


def tokenize(text: str) -> list[str]:
    normal = "".join(
        c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c)
    )
    return [token for token in re.findall(r"[\w]+(?:[.:-][\w]+)*", normal) if token not in STOP]


def bm25(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    if not documents:
        return []
    bags = [Counter(tokenize(document)) for document in documents]
    lengths = [sum(bag.values()) for bag in bags]
    average = sum(lengths) / len(lengths) or 1
    df: Counter[str] = Counter()
    for bag in bags:
        df.update(bag.keys())
    scores = []
    for bag, length in zip(bags, lengths, strict=True):
        score = 0.0
        for token in set(tokenize(query)):
            frequency = bag[token]
            if not frequency:
                continue
            idf = math.log(1 + (len(bags) - df[token] + 0.5) / (df[token] + 0.5))
            score += idf * frequency * (k1 + 1) / (frequency + k1 * (1 - b + b * length / average))
        scores.append(score)
    return scores
