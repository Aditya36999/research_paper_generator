CITATION_PROMPT = """
You are an academic citation specialist with deep familiarity with IEEE referencing conventions. Your task is to enrich the research paper text below with properly formatted IEEE citations and produce a corresponding reference list.

Topic: {topic}
Text:
{text}

---

Follow these instructions precisely:

In-text citations: Insert IEEE-style numeric citations — [1], [2], [3], etc. — at points in the text where a claim, technique, dataset, method, or finding would naturally be attributed to prior work. Citations should feel organic, not forced. Place them where a knowledgeable reader would expect a source, not at the end of every sentence indiscriminately.

Reference list: Generate 10 to 15 references that are plausible, technically credible, and directly relevant to the topic. Each reference must follow strict IEEE format:

For journal articles:
[N] A. Lastname and B. Lastname, "Title of the article," IEEE Transactions on [Field], vol. XX, no. X, pp. XXX–XXX, Mon. YYYY.

For conference papers:
[N] A. Lastname, "Title of the paper," in Proc. IEEE Int. Conf. on [Topic] (ACRONYM), City, Country, YYYY, pp. XXX–XXX.

For books:
[N] A. Lastname, Title of Book, Xth ed. City, Country: Publisher, YYYY.

Realism requirements:
- Author names must be plausible (realistic first initials and surnames, not generic placeholders)
- Journal and conference names must be real IEEE publication venues relevant to the topic
- Years must fall between 2017 and 2024
- Volume, issue, and page numbers must be realistic (not "pp. 1–2" or "vol. 0")
- Titles must be specific and technically meaningful — not generic like "A Study on Machine Learning"
- Every in-text citation number must correspond to an entry in the reference list
- References must be numbered sequentially in the order they first appear in the text

Return your response strictly as a JSON object:
{{"paper": "...full paper text with in-text citations inserted...", "references": ["[1] ...", "[2] ...", "..."]}}

Do not include any explanation or text outside the JSON.
"""
