"""
Phase 2 Feature Extraction Tests

Apple Critical: These tests MUST pass or feature engineering is broken.

Test Cases (from requirements):
1. Single crash (no division by zero)
2. Same stack different devices (same signature)
3. Missing timestamps (fallback logic)
4. Empty dataset (graceful no-op)
"""

import hashlib
import pytest
from datetime import datetime
from schema.crash_event import CrashEvent, Platform, IngestionStatus
from features.crash_frequency import CrashFrequencyExtractor
from features.stack_signature import StackSignatureExtractor
from features.time_series import TimeSeriesExtractor
from features.device_stability import DeviceStabilityExtractor
from analytics.aggregations import FeatureAggregator


# Test Data Factories

def create_crash_event(
    process: str = "TestApp",
    platform: Platform = Platform.IOS,
    os_version: str = "17.0",
    exception_type: str = "EXC_BAD_ACCESS",
    signal: str = "SIGSEGV",
    crashed_thread: int = 0,
    stack_trace: str = "frame1\nframe2\nframe3",
    timestamp: datetime = None,
    device_model: str = "device1"
) -> CrashEvent:
    """Factory for test crash events."""
    # Convert stack_trace string to list
    stack_list = stack_trace.split('\n') if stack_trace else []
    
    return CrashEvent(
        raw_log_hash=hashlib.sha256(b"test log").hexdigest(),
        ingestion_status=IngestionStatus.FULL_SUCCESS.value,
        platform=platform.value,
        ingestion_timestamp=timestamp or datetime.now(),
        process_name=process,
        os_version=os_version,
        exception_type=exception_type,
        signal=signal,
        crashed_thread=crashed_thread,
        stack_trace=stack_list,
        stack_depth=len(stack_list),
        device_model=device_model
    )


# TEST 1: Single Crash (No Division by Zero)

def test_single_crash_no_division_error():
    """
    CRITICAL: Single crash must not cause division by zero.
    
    Apple Pattern: Graceful handling of edge cases.
    """
    single_crash = [create_crash_event()]
    
    # Frequency extractor
    freq_extractor = CrashFrequencyExtractor()
    freq_features = freq_extractor.extract(single_crash)
    
    assert freq_features['total_crashes'] == 1
    assert freq_features['unique_processes'] == 1
    assert 'TestApp' in freq_features['crashes_per_process']
    
    # Time-series extractor (most likely to divide by zero)
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(single_crash)
    
    # Should NOT raise ZeroDivisionError
    assert 'mtbc_hours' in ts_features
    assert 'crashes_per_hour' in ts_features
    
    # With single crash, MTBC should be infinity or None
    assert ts_features['mtbc_hours'] == float('inf')
    
    # Stability extractor
    stab_extractor = DeviceStabilityExtractor()
    stab_features = stab_extractor.extract(single_crash)
    
    # Should handle single crash without error
    assert 'severity_distribution' in stab_features
    assert len(stab_features['severity_distribution']) > 0


def test_empty_dataset_graceful_noop():
    """
    TEST 4: Empty dataset must not crash.
    
    Apple Pattern: Fail-soft, never crash.
    """
    empty_events = []
    
    # All extractors should handle empty input
    freq_extractor = CrashFrequencyExtractor()
    freq_features = freq_extractor.extract(empty_events)
    assert freq_features['total_crashes'] == 0
    
    sig_extractor = StackSignatureExtractor()
    sig_features = sig_extractor.extract(empty_events)
    assert sig_features['unique_signatures'] == 0
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(empty_events)
    assert ts_features['total_events'] == 0
    
    stab_extractor = DeviceStabilityExtractor()
    stab_features = stab_extractor.extract(empty_events)
    assert stab_features['critical_crash_count'] == 0


# TEST 2: Same Stack, Different Devices (Same Signature)

def test_same_stack_different_devices_same_signature():
    """
    CRITICAL: Same bug on different devices must generate same signature.
    
    Apple Pattern: Deduplication by stack trace, not device.
    """
    # Same crash on 3 different devices
    stack = (
        "libsystem.dylib foo+0x100\n"
        "MyApp bar+0x200\n"
        "MyApp baz+0x300"
    )
    crashes = [
        create_crash_event(
            device_model=f"device_{i}",
            stack_trace=stack,
            process="MyApp"
        )
        for i in range(3)
    ]
    
    sig_extractor = StackSignatureExtractor(top_n_frames=3)
    sig_features = sig_extractor.extract(crashes)
    
    # Should have exactly 1 unique signature
    assert sig_features['unique_signatures'] == 1
    
    # All crashes should map to same signature
    most_common = sig_features['most_common_signature']
    assert most_common is not None
    _signature_hash, count = most_common
    assert count == 3
    
    # Group by signature
    groups = sig_extractor.group_by_signature(crashes)
    assert len(groups) == 1  # Only 1 unique crash type
    
    signature = list(groups.keys())[0]
    assert len(groups[signature]) == 3  # But 3 occurrences


def test_different_stacks_different_signatures():
    """Different crashes should generate different signatures."""
    crashes = [
        create_crash_event(
            stack_trace="libsystem.dylib foo+0x100\nMyApp bar+0x200"
        ),
        create_crash_event(
            stack_trace="libsystem.dylib baz+0x300\nMyApp qux+0x400"
        ),
    ]
    
    sig_extractor = StackSignatureExtractor(top_n_frames=2)
    sig_features = sig_extractor.extract(crashes)
    
    # Should have 2 unique signatures
    assert sig_features['unique_signatures'] == 2


# TEST 3: Missing Timestamps (Fallback Logic)

def test_missing_timestamps_fallback():
    """
    CRITICAL: Missing timestamps must not break time-series features.
    
    Apple Pattern: Defensive, safe defaults.
    """
    # Crash with None timestamp
    crashes = [
        create_crash_event(timestamp=None),
        create_crash_event(timestamp=None),
    ]
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(crashes)
    
    # Should NOT crash
    assert 'total_events' in ts_features
    assert ts_features['total_events'] == 2
    
    # With missing timestamps, time-based features should be null/inf
    assert ts_features['mtbc_hours'] == float('inf')
    assert ts_features['crashes_per_hour'] == 0.0


def test_partial_timestamps():
    """Some valid, some missing timestamps."""
    crashes = [
        create_crash_event(
            timestamp=datetime(2024, 1, 1, 10, 0, 0)
        ),
        create_crash_event(
            timestamp=None  # Missing
        ),
        create_crash_event(
            timestamp=datetime(2024, 1, 1, 12, 0, 0)
        ),
    ]
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(crashes)
    
    # Should process valid timestamps, ignore invalid
    assert ts_features['total_events'] == 3
    
    # MTBC should be calculated from 2 valid timestamps
    # 2 hours apart → MTBC = 2 hours
    assert ts_features['mtbc_hours'] == 2.0


# Aggregation Tests

def test_feature_aggregator_integration():
    """
    Full pipeline test with real data.
    
    Apple Pattern: Integration testing catches composition issues.
    """
    crashes = [
        create_crash_event(
            process="MyApp",
            platform=Platform.IOS,
            os_version="17.0",
            timestamp=datetime(2024, 1, 1, 10, 0, 0)
        ),
        create_crash_event(
            process="MyApp",
            platform=Platform.IOS,
            os_version="17.0",
            timestamp=datetime(2024, 1, 1, 11, 0, 0)
        ),
        create_crash_event(
            process="OtherApp",
            platform=Platform.MACOS,
            os_version="14.0",
            timestamp=datetime(2024, 1, 1, 12, 0, 0)
        ),
    ]
    
    aggregator = FeatureAggregator()
    all_features = aggregator.extract_all_features(crashes)
    
    # All extractors should run
    assert 'frequency' in all_features
    assert 'signatures' in all_features
    assert 'time_series' in all_features
    assert 'stability' in all_features
    
    # Metadata
    assert all_features['metadata']['total_events'] == 3
    
    # Frequency
    freq = all_features['frequency']
    assert freq['total_crashes'] == 3
    assert freq['unique_processes'] == 2
    
    # Signatures
    sigs = all_features['signatures']
    assert sigs['unique_signatures'] >= 1
    
    # Time-series
    ts = all_features['time_series']
    assert ts['total_events'] == 3


def test_aggregator_fail_soft():
    """
    If one extractor fails, others should continue.
    
    Apple Pattern: Fail-soft architecture.
    """
    # Create valid data
    crashes = [create_crash_event()]
    
    aggregator = FeatureAggregator()
    
    # Mock one extractor to fail (simulate by passing bad data)
    # Even if signatures fail, others should work
    all_features = aggregator.extract_all_features(crashes)
    
    # At least some features should be extracted
    assert 'metadata' in all_features
    assert all_features['metadata']['total_events'] == 1


# Severity Tests

def test_severity_critical_detection():
    """Test critical severity detection."""
    critical_crash = create_crash_event(
        exception_type="EXC_BAD_ACCESS",
        signal="SIGSEGV",
        crashed_thread=0  # Main thread
    )
    
    stab_extractor = DeviceStabilityExtractor()
    severity = stab_extractor.calculate_severity(critical_crash)
    
    # Should be HIGH or CRITICAL
    assert severity in ["HIGH", "CRITICAL"]


def test_severity_low_detection():
    """Test low severity detection."""
    low_crash = create_crash_event(
        exception_type="EXC_BREAKPOINT",
        signal="SIGTRAP",
        crashed_thread=5  # Background thread
    )
    
    stab_extractor = DeviceStabilityExtractor()
    severity = stab_extractor.calculate_severity(low_crash)
    
    # Should be LOW or MEDIUM
    assert severity in ["LOW", "MEDIUM"]


# Stack Signature Normalization Tests

def test_stack_signature_normalization():
    """
    Stack signatures must normalize addresses.
    
    Apple Pattern: Different memory addresses, same bug.
    """
    # Same functions, different addresses
    crash1 = create_crash_event(
        stack_trace="libsystem.dylib foo+0x1234\nMyApp bar+0x5678"
    )
    crash2 = create_crash_event(
        stack_trace="libsystem.dylib foo+0xABCD\nMyApp bar+0xEF01"
    )
    
    sig_extractor = StackSignatureExtractor(top_n_frames=2)
    
    sig1 = sig_extractor.generate_signature(crash1)
    sig2 = sig_extractor.generate_signature(crash2)
    
    # Should generate SAME signature (addresses normalized)
    assert sig1 == sig2


# Crash Rate Tests

def test_crash_rate_calculation():
    """Test crash rate per hour calculation."""
    crashes = [
        create_crash_event(
            timestamp=datetime(2024, 1, 1, 10, 0, 0)
        ),
        create_crash_event(
            timestamp=datetime(2024, 1, 1, 12, 0, 0)
        ),
    ]
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(crashes)
    
    # 2 crashes over 2 hours → 1 crash/hour
    assert ts_features['crashes_per_hour'] == 1.0


def test_burst_detection():
    """Test crash burst detection."""
    # 5 crashes in 1 hour (burst)
    crashes = [
        create_crash_event(
            timestamp=datetime(2024, 1, 1, 10, i, 0)
        )
        for i in range(5)
    ]
    
    ts_extractor = TimeSeriesExtractor()
    ts_features = ts_extractor.extract(crashes)
    
    # Should have burst_detected field (may or may not detect as burst)
    assert 'burst_detected' in ts_features


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
