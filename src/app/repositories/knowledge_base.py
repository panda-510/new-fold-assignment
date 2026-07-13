from pathlib import Path

from app.schemas.tools import KnowledgeBaseItem


class KnowledgeBaseRepository:
    def __init__(self, kb_directory: Path) -> None:
        self._kb_directory = kb_directory

    def search(self, query: str) -> list[KnowledgeBaseItem]:
        clean_query = "".join(c if c.isalnum() else " " for c in query.lower())
        stopwords = {"what", "your", "for", "the", "and", "with", "how", "you", "are", "this", "query"}
        normalized_terms = {
            term for term in clean_query.split()
            if len(term) > 2 and term not in stopwords
        }
        
        weak_terms = {"policy", "support", "contact", "update", "method", "change"}
        results: list[tuple[int, KnowledgeBaseItem]] = []
        for path in sorted(self._kb_directory.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            text_lower = text.lower()
            matching_terms = {term for term in normalized_terms if text_lower.count(term) > 0}
            if not matching_terms:
                continue
            # If only weak/generic terms matched, ignore the result to prevent false positives
            if not (matching_terms - weak_terms):
                continue
                
            score = sum(text_lower.count(term) for term in matching_terms)
            title = text.splitlines()[0].lstrip("# ").strip() if text else path.stem
            snippet = next((line.strip() for line in text.splitlines()[1:] if line.strip()), "")
            results.append(
                (
                    score,
                    KnowledgeBaseItem(
                        source_id=path.stem,
                        title=title,
                        snippet=snippet,
                        location=str(path),
                    ),
                )
            )
        results.sort(key=lambda item: item[0], reverse=True)
        return [item for _, item in results[:5]]

