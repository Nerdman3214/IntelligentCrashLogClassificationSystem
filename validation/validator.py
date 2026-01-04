"""
Crash Log Validator - Apple-style defensive validation.

This module provides validation for crash logs BEFORE parsing.

Apple Principle: Fail fast on garbage, but recover gracefully.
"""

import os
from typing import Tuple, Optional
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """
    Result of crash log validation.
    
    Not a simple boolean - provides actionable information.
    """
    is_valid: bool
    error_message: Optional[str] = None
    warning_message: Optional[str] = None
    sanitized_content: Optional[str] = None


class CrashLogValidator:
    """
    Validator for crash log input.
    
    Apple Engineering: Validate input, but don't block on edge cases.
    """
    
    # Validation thresholds
    MIN_LOG_SIZE = 10  # bytes
    MAX_LOG_SIZE = 50 * 1024 * 1024  # 50MB - prevent memory bombs
    MAX_LINE_LENGTH = 100000  # Prevent regex catastrophic backtracking
    
    @staticmethod
    def validate_file(file_path: str) -> ValidationResult:
        """
        Validate a crash log file.
        
        Apple Pattern: Check file-level issues before reading.
        """
        # Check file exists
        if not os.path.exists(file_path):
            return ValidationResult(
                is_valid=False,
                error_message=f"File not found: {file_path}"
            )
        
        # Check file is readable
        if not os.access(file_path, os.R_OK):
            return ValidationResult(
                is_valid=False,
                error_message=f"File not readable: {file_path}"
            )
        
        # Check file size
        try:
            file_size = os.path.getsize(file_path)
            
            if file_size < CrashLogValidator.MIN_LOG_SIZE:
                return ValidationResult(
                    is_valid=False,
                    error_message=f"File too small ({file_size} bytes)"
                )
            
            if file_size > CrashLogValidator.MAX_LOG_SIZE:
                return ValidationResult(
                    is_valid=False,
                    error_message=(
                        f"File too large ({file_size} bytes). "
                        f"Max: {CrashLogValidator.MAX_LOG_SIZE}"
                    )
                )
            
        except OSError as e:
            return ValidationResult(
                is_valid=False,
                error_message=f"Cannot stat file: {str(e)}"
            )
        
        # Read and validate content
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            return CrashLogValidator.validate_content(content)
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                error_message=f"Cannot read file: {str(e)}"
            )
    
    @staticmethod
    def validate_content(content: str) -> ValidationResult:
        """
        Validate crash log content.
        
        Defensive: Handle binary data, encoding issues, malformed input.
        """
        # Empty content
        if not content or not content.strip():
            return ValidationResult(
                is_valid=True,  # Valid, but will get FALLBACK parse
                warning_message="Empty log content",
                sanitized_content=""
            )
        
        # Check for binary data (common mistake)
        if CrashLogValidator._is_binary(content):
            return ValidationResult(
                is_valid=False,
                error_message="Binary data detected - expected text"
            )
        
        # Check for extremely long lines (DoS protection)
        lines = content.split('\n')
        max_line_len = max(len(line) for line in lines) if lines else 0
        
        if max_line_len > CrashLogValidator.MAX_LINE_LENGTH:
            return ValidationResult(
                is_valid=True,
                warning_message=(
                    f"Very long lines detected ({max_line_len} chars). "
                    "Truncating for safety."
                ),
                sanitized_content=CrashLogValidator._truncate_lines(content)
            )
        
        # Sanitize encoding issues
        sanitized = CrashLogValidator._sanitize_encoding(content)
        
        if sanitized != content:
            return ValidationResult(
                is_valid=True,
                warning_message="Encoding issues detected and fixed",
                sanitized_content=sanitized
            )
        
        # All good
        return ValidationResult(
            is_valid=True,
            sanitized_content=content
        )
    
    @staticmethod
    def _is_binary(content: str, threshold: float = 0.3) -> bool:
        """
        Check if content appears to be binary data.
        
        Heuristic: If >30% of chars are non-printable, likely binary.
        """
        if not content:
            return False
        
        non_printable = sum(
            1 for char in content[:1000]  # Sample first 1KB
            if ord(char) < 32 and char not in '\n\r\t'
        )
        
        ratio = non_printable / min(len(content), 1000)
        return ratio > threshold
    
    @staticmethod
    def _sanitize_encoding(content: str) -> str:
        """
        Clean up encoding issues.
        
        Apple Pattern: Don't reject, fix what you can.
        """
        try:
            # Remove control characters (0x00-0x1F except \n, \r, \t)
            import re
            cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', content)
            # Re-encode to remove problematic chars
            cleaned = cleaned.encode('utf-8', errors='ignore')
            cleaned = cleaned.decode('utf-8', errors='ignore')
            return cleaned
        except Exception:
            # If even this fails, return original
            return content
    
    @staticmethod
    def _truncate_lines(content: str,
                       max_length: int = MAX_LINE_LENGTH) -> str:
        """
        Truncate extremely long lines for safety.
        
        Prevents regex DoS attacks.
        """
        lines = content.split('\n')
        truncated_lines = []
        
        for line in lines:
            if len(line) > max_length:
                truncated_lines.append(
                    line[:max_length] + " ...[TRUNCATED]"
                )
            else:
                truncated_lines.append(line)
        
        return '\n'.join(truncated_lines)
    
    @staticmethod
    def validate_batch(file_paths: list) -> Tuple[list, list]:
        """
        Validate multiple files.
        
        Returns: (valid_paths, invalid_paths_with_errors)
        """
        valid = []
        invalid = []
        
        for path in file_paths:
            result = CrashLogValidator.validate_file(path)
            if result.is_valid:
                valid.append(path)
            else:
                invalid.append((path, result.error_message))
        
        return valid, invalid
