def format_section(text: str) -> str:
    # Add paragraph breaks, clean up whitespace, etc.
    paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
    return '\n\n'.join(paragraphs)
