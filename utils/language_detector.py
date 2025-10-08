"""
Programming language detection utilities.
"""
import re
from pathlib import Path
from typing import Optional, Dict


# Language patterns and extensions
LANGUAGE_EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".java": "java",
    ".kt": "kotlin",
    ".rs": "rust",
    ".c": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".h": "c",
    ".hpp": "cpp",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".m": "objective-c",
    ".cs": "csharp",
    ".sh": "shell",
    ".bash": "shell",
    ".zsh": "shell",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".json": "json",
    ".xml": "xml",
    ".html": "html",
    ".css": "css",
    ".scss": "scss",
    ".sql": "sql",
    ".r": "r",
    ".R": "r",
    ".scala": "scala",
    ".clj": "clojure",
    ".ex": "elixir",
    ".exs": "elixir",
    ".erl": "erlang",
    ".lua": "lua",
    ".vim": "vimscript",
    ".dart": "dart",
}


LANGUAGE_PATTERNS = {
    "python": [
        r"^#!/usr/bin/(env )?python",
        r"^import \w+",
        r"^from \w+ import",
        r"def \w+\(",
        r"class \w+:",
    ],
    "javascript": [
        r"^#!/usr/bin/(env )?node",
        r"require\(['\"]",
        r"import .* from ['\"]",
        r"export (default |const |function )",
        r"console\.log\(",
    ],
    "typescript": [
        r"interface \w+",
        r"type \w+ =",
        r":\s*(string|number|boolean|any)",
        r"<\w+>",
    ],
    "go": [
        r"^package \w+",
        r"^import \(",
        r"func \w+\(",
        r":= ",
    ],
    "ruby": [
        r"^#!/usr/bin/(env )?ruby",
        r"^require ['\"]",
        r"def \w+",
        r"class \w+ < ",
    ],
}


def get_file_language(filename: str) -> Optional[str]:
    """Get programming language from filename."""
    path = Path(filename)
    extension = path.suffix.lower()
    
    return LANGUAGE_EXTENSIONS.get(extension)


def detect_language(content: str, filename: Optional[str] = None) -> Optional[str]:
    """
    Detect programming language from content and/or filename.
    
    Args:
        content: File content
        filename: Optional filename for extension-based detection
        
    Returns:
        Detected language or None
    """
    # Try filename first
    if filename:
        lang = get_file_language(filename)
        if lang:
            return lang
    
    # Try pattern matching
    for language, patterns in LANGUAGE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, content, re.MULTILINE):
                return language
    
    return None


def get_language_info(language: str) -> Dict:
    """Get information about a programming language."""
    info = {
        "python": {
            "name": "Python",
            "extensions": [".py", ".pyw", ".pyx"],
            "linters": ["flake8", "pylint", "black"],
            "style_guide": "PEP 8"
        },
        "javascript": {
            "name": "JavaScript",
            "extensions": [".js", ".jsx", ".mjs"],
            "linters": ["eslint", "jshint", "prettier"],
            "style_guide": "Airbnb/Standard"
        },
        "typescript": {
            "name": "TypeScript",
            "extensions": [".ts", ".tsx"],
            "linters": ["eslint", "tslint", "prettier"],
            "style_guide": "TypeScript Style Guide"
        },
        "go": {
            "name": "Go",
            "extensions": [".go"],
            "linters": ["golangci-lint", "gofmt", "golint"],
            "style_guide": "Effective Go"
        },
    }
    
    return info.get(language, {
        "name": language.title(),
        "extensions": [],
        "linters": [],
        "style_guide": "Unknown"
    })


def is_test_file(filename: str) -> bool:
    """Check if filename indicates a test file."""
    name_lower = filename.lower()
    
    test_patterns = [
        "_test.",
        ".test.",
        "test_",
        "_spec.",
        ".spec.",
        "spec_",
        "/tests/",
        "/test/",
        "/__tests__/",
    ]
    
    return any(pattern in name_lower for pattern in test_patterns)


def is_config_file(filename: str) -> bool:
    """Check if filename is a configuration file."""
    config_patterns = [
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".ini",
        ".conf",
        ".config",
        "Dockerfile",
        "docker-compose",
        ".env",
        "requirements.txt",
        "package.json",
        "tsconfig.json",
        "go.mod",
    ]
    
    name_lower = filename.lower()
    return any(pattern in name_lower for pattern in config_patterns)

