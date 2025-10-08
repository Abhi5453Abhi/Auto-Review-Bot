"""
Git diff parsing utilities.
"""
import re
from typing import List, Dict, Tuple


def parse_diff(diff_text: str) -> List[Dict]:
    """
    Parse git diff output.
    
    Returns list of changed hunks with line information.
    """
    hunks = []
    current_file = None
    
    lines = diff_text.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # File header
        if line.startswith('diff --git'):
            # Extract filenames
            match = re.search(r'diff --git a/(.*) b/(.*)', line)
            if match:
                current_file = match.group(2)
        
        # Hunk header
        elif line.startswith('@@'):
            match = re.search(r'@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@', line)
            if match and current_file:
                old_start = int(match.group(1))
                old_lines = int(match.group(2)) if match.group(2) else 1
                new_start = int(match.group(3))
                new_lines = int(match.group(4)) if match.group(4) else 1
                
                # Parse hunk content
                hunk_lines = []
                j = i + 1
                while j < len(lines) and not lines[j].startswith('@@') and not lines[j].startswith('diff'):
                    hunk_lines.append(lines[j])
                    j += 1
                
                hunks.append({
                    'file': current_file,
                    'old_start': old_start,
                    'old_lines': old_lines,
                    'new_start': new_start,
                    'new_lines': new_lines,
                    'content': hunk_lines
                })
                
                i = j - 1
        
        i += 1
    
    return hunks


def extract_changed_lines(diff_text: str) -> Dict[str, List[int]]:
    """
    Extract line numbers that were changed for each file.
    
    Returns dict mapping filename to list of changed line numbers.
    """
    changed_lines = {}
    current_file = None
    current_line = 0
    
    for line in diff_text.split('\n'):
        # File header
        if line.startswith('diff --git'):
            match = re.search(r'diff --git a/(.*) b/(.*)', line)
            if match:
                current_file = match.group(2)
                changed_lines[current_file] = []
        
        # Hunk header
        elif line.startswith('@@'):
            match = re.search(r'@@ -\d+,?\d* \+(\d+),?(\d*) @@', line)
            if match:
                current_line = int(match.group(1))
        
        # Changed line
        elif current_file and (line.startswith('+') or line.startswith('-')):
            if line.startswith('+') and not line.startswith('+++'):
                changed_lines[current_file].append(current_line)
                current_line += 1
            elif line.startswith('-') and not line.startswith('---'):
                # Don't increment line for deletions
                pass
        
        # Context line
        elif current_file and line.startswith(' '):
            current_line += 1
    
    return changed_lines


def get_added_lines(diff_text: str) -> Dict[str, List[Tuple[int, str]]]:
    """
    Get all added lines with their content.
    
    Returns dict mapping filename to list of (line_number, content) tuples.
    """
    added_lines = {}
    current_file = None
    current_line = 0
    
    for line in diff_text.split('\n'):
        # File header
        if line.startswith('diff --git'):
            match = re.search(r'diff --git a/(.*) b/(.*)', line)
            if match:
                current_file = match.group(2)
                added_lines[current_file] = []
        
        # Hunk header
        elif line.startswith('@@'):
            match = re.search(r'@@ -\d+,?\d* \+(\d+),?(\d*) @@', line)
            if match:
                current_line = int(match.group(1))
        
        # Added line
        elif current_file and line.startswith('+') and not line.startswith('+++'):
            content = line[1:]  # Remove '+' prefix
            added_lines[current_file].append((current_line, content))
            current_line += 1
        
        # Context line
        elif current_file and line.startswith(' '):
            current_line += 1
        
        # Deleted line (don't increment)
        elif current_file and line.startswith('-') and not line.startswith('---'):
            pass
    
    return added_lines


def diff_stats(diff_text: str) -> Dict:
    """
    Calculate statistics from diff.
    
    Returns dict with additions, deletions, and files changed.
    """
    files_changed = set()
    additions = 0
    deletions = 0
    
    for line in diff_text.split('\n'):
        if line.startswith('diff --git'):
            match = re.search(r'diff --git a/(.*) b/(.*)', line)
            if match:
                files_changed.add(match.group(2))
        elif line.startswith('+') and not line.startswith('+++'):
            additions += 1
        elif line.startswith('-') and not line.startswith('---'):
            deletions += 1
    
    return {
        'files_changed': len(files_changed),
        'additions': additions,
        'deletions': deletions,
        'total_changes': additions + deletions
    }

