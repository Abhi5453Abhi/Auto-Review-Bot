"""
Tests for formatting utilities.
"""
import pytest
from utils.formatters import (
    format_grade, format_duration, format_file_size,
    format_number, format_percentage, format_cost
)


class TestFormatters:
    """Test suite for formatter utilities."""
    
    def test_format_grade_excellent(self):
        """Test grade formatting for excellent score."""
        result = format_grade(9.5)
        assert "🌟" in result
        assert "9.5" in result
    
    def test_format_grade_good(self):
        """Test grade formatting for good score."""
        result = format_grade(8.2)
        assert "👍" in result
        assert "8.2" in result
    
    def test_format_grade_poor(self):
        """Test grade formatting for poor score."""
        result = format_grade(5.0)
        assert "❌" in result
        assert "5.0" in result
    
    def test_format_grade_none(self):
        """Test grade formatting for None value."""
        result = format_grade(None)
        assert result == "N/A"
    
    def test_format_duration_seconds(self):
        """Test duration formatting in seconds."""
        assert "2.5s" in format_duration(2.5)
    
    def test_format_duration_minutes(self):
        """Test duration formatting in minutes."""
        result = format_duration(125.0)
        assert "m" in result
    
    def test_format_duration_hours(self):
        """Test duration formatting in hours."""
        result = format_duration(7200.0)
        assert "h" in result
    
    def test_format_file_size_bytes(self):
        """Test file size formatting in bytes."""
        assert format_file_size(500) == "500B"
    
    def test_format_file_size_kb(self):
        """Test file size formatting in KB."""
        result = format_file_size(5000)
        assert "KB" in result
    
    def test_format_file_size_mb(self):
        """Test file size formatting in MB."""
        result = format_file_size(5000000)
        assert "MB" in result
    
    def test_format_number(self):
        """Test number formatting with commas."""
        assert format_number(1234567) == "1,234,567"
    
    def test_format_percentage(self):
        """Test percentage formatting."""
        result = format_percentage(75, 100)
        assert result == "75.0%"
    
    def test_format_cost(self):
        """Test cost formatting."""
        result = format_cost(123.456)
        assert "$" in result
        assert "123.46" in result

