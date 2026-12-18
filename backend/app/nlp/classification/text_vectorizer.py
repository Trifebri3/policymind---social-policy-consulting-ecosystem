"""Configurable TF-IDF text vectorizer for multi-label issue classification."""

from dataclasses import asdict, dataclass
from typing import Any

from scipy.sparse import spmatrix
from sklearn.feature_extraction.text import TfidfVectorizer


@dataclass(frozen=True)
class VectorizerConfig:
    """Configuration for TF-IDF vectorization."""

    max_features: int = 5000
    ngram_min: int = 1
    ngram_max: int = 2
    min_df: int = 1
    sublinear_tf: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class TextVectorizer:
    """Wrapper around scikit-learn TfidfVectorizer ensuring train-only fitting."""

    def __init__(self, config: VectorizerConfig | None = None) -> None:
        self.config = config or VectorizerConfig()
        self._vectorizer = TfidfVectorizer(
            max_features=self.config.max_features,
            ngram_range=(self.config.ngram_min, self.config.ngram_max),
            min_df=self.config.min_df,
            sublinear_tf=self.config.sublinear_tf,
            lowercase=True,
        )
        self._is_fitted = False

    @property
    def is_fitted(self) -> bool:
        return self._is_fitted

    @property
    def vocabulary_size(self) -> int:
        if not self._is_fitted:
            return 0
        return len(self._vectorizer.vocabulary_)

    def fit_transform(self, texts: list[str]) -> spmatrix:
        """Fit TF-IDF vocabulary on training texts only and transform them."""
        matrix = self._vectorizer.fit_transform(texts)
        self._is_fitted = True
        return matrix

    def transform(self, texts: list[str]) -> spmatrix:
        """Transform validation, test, or inference texts without refitting."""
        if not self._is_fitted:
            raise RuntimeError("TextVectorizer must be fitted on training data before calling transform().")
        return self._vectorizer.transform(texts)
