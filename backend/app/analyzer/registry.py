from collections.abc import Sequence

from app.analyzer.python_ast import PythonAnalyzer
from app.analyzer.types import (
    DEFAULT_LIMITS,
    AnalysisError,
    Analyzer,
    CodeSymbol,
    Limits,
)


class AnalyzerRegistry:
    def __init__(self, analyzers: Sequence[Analyzer] = (PythonAnalyzer(),)) -> None:
        self.analyzers = tuple(analyzers)

    def analyze_source(
        self, source: str, path: str, limits: Limits = DEFAULT_LIMITS
    ) -> list[CodeSymbol]:
        analyzer = next((item for item in self.analyzers if item.supports(path)), None)
        if analyzer is None:
            raise AnalysisError(
                "UNSUPPORTED_LANGUAGE",
                "该文件类型没有可用的静态分析器。",
                "unsupported",
            )
        return analyzer.analyze(source, path, limits)


analyze_source = AnalyzerRegistry().analyze_source
