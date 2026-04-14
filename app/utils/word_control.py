def enforce_word_limit(text: str, min_words: int, max_words: int) -> str:
    words = text.split()
    if len(words) < min_words:
        # Pad with empty lines if too short
        text += '\n' * ((min_words - len(words)) // 10)
    elif len(words) > max_words:
        text = ' '.join(words[:max_words])
    return text
