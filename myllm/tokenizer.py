"""Byte-level tokenizer.

Every UTF-8 byte is one token (vocab size 256), so it works for any language
(English, Hindi, code, emoji) with no training step. Simple and robust; a
learned BPE tokenizer would make sequences shorter, but this keeps the project
dependency-free.

Author: Naveen Sharma (https://www.linkedin.com/in/naveen-sharma-6b5443164/)
"""

VOCAB_SIZE = 256


def encode(text: str) -> list[int]:
    return list(text.encode("utf-8"))


def decode(ids: list[int]) -> str:
    return bytes(ids).decode("utf-8", errors="replace")
