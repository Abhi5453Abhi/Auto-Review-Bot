"""
Tests for language detection utilities.
"""
import pytest
from utils.language_detector import (
    get_file_language, detect_language, is_test_file, is_config_file
)


class TestLanguageDetector:
    """Test suite for language detection."""
    
    def test_get_file_language_python(self):
        """Test Python file detection."""
        assert get_file_language("script.py") == "python"
        assert get_file_language("module.pyw") == "python"
    
    def test_get_file_language_javascript(self):
        """Test JavaScript file detection."""
        assert get_file_language("app.js") == "javascript"
        assert get_file_language("component.jsx") == "javascript"
    
    def test_get_file_language_typescript(self):
        """Test TypeScript file detection."""
        assert get_file_language("app.ts") == "typescript"
        assert get_file_language("component.tsx") == "typescript"
    
    def test_get_file_language_go(self):
        """Test Go file detection."""
        assert get_file_language("main.go") == "go"
    
    def test_detect_language_python_import(self):
        """Test Python detection from import statement."""
        code = "import os\nimport sys"
        assert detect_language(code) == "python"
    
    def test_detect_language_javascript_require(self):
        """Test JavaScript detection from require statement."""
        code = "const express = require('express');"
        assert detect_language(code) == "javascript"
    
    def test_detect_language_go_package(self):
        """Test Go detection from package statement."""
        code = "package main\n\nfunc main() {"
        assert detect_language(code) == "go"
    
    def test_is_test_file(self):
        """Test test file detection."""
        assert is_test_file("test_module.py") is True
        assert is_test_file("module_test.py") is True
        assert is_test_file("src/tests/test_app.js") is True
        assert is_test_file("regular_file.py") is False
    
    def test_is_config_file(self):
        """Test configuration file detection."""
        assert is_config_file("package.json") is True
        assert is_config_file("config.yaml") is True
        assert is_config_file("Dockerfile") is True
        assert is_config_file("requirements.txt") is True
        assert is_config_file("main.py") is False

