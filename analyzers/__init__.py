"""
Language-specific code analyzers.
"""
from analyzers.javascript_analyzer import JavaScriptAnalyzer
from analyzers.typescript_analyzer import TypeScriptAnalyzer
from analyzers.go_analyzer import GoAnalyzer

__all__ = [
    'JavaScriptAnalyzer',
    'TypeScriptAnalyzer',
    'GoAnalyzer',
]

