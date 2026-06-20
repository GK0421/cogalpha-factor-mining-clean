"""Tests for termination conditions.

Verify that terminators stop when conditions are met.
"""

import pytest
from cogalpha.evolution.termination import (
    MaxGenerationTerminator,
    NoImprovementTerminator,
    CompositeTerminator,
)


class TestMaxGenerationTerminator:
    """Test max generation terminator."""

    def test_stop_at_max(self):
        t = MaxGenerationTerminator(max_generations=3)
        result = t.check(generation_id=3)
        assert result.should_stop

    def test_continue_before_max(self):
        t = MaxGenerationTerminator(max_generations=3)
        result = t.check(generation_id=2)
        assert not result.should_stop

    def test_zero_max_generations(self):
        t = MaxGenerationTerminator(max_generations=0)
        result = t.check(generation_id=0)
        assert result.should_stop


class TestNoImprovementTerminator:
    """Test no improvement terminator."""

    def test_stop_after_no_improvement(self):
        t = NoImprovementTerminator(no_improvement_rounds=2)
        t.check(0, 0.5)  # best = 0.5
        t.check(1, 0.5)  # no improvement
        result = t.check(2, 0.5)  # no improvement for 2 rounds
        assert result.should_stop

    def test_continue_with_improvement(self):
        t = NoImprovementTerminator(no_improvement_rounds=2)
        t.check(0, 0.5)
        result = t.check(1, 0.6)  # improvement
        assert not result.should_stop

    def test_none_score(self):
        t = NoImprovementTerminator(no_improvement_rounds=2)
        result = t.check(0, None)
        assert not result.should_stop

    def test_min_improvement(self):
        t = NoImprovementTerminator(no_improvement_rounds=2, min_improvement=0.01)
        t.check(0, 0.5)
        t.check(1, 0.52)  # improvement = 0.02 > 0.01
        result = t.check(2, 0.52)
        assert not result.should_stop

    def test_diagnostics_on_stop(self):
        t = NoImprovementTerminator(no_improvement_rounds=2)
        t.check(0, 0.5)
        t.check(1, 0.5)
        result = t.check(2, 0.5)
        assert result.diagnostics is not None
        assert "best_score" in result.diagnostics


class TestCompositeTerminator:
    """Test composite terminator."""

    def test_first_terminator_wins(self):
        t = CompositeTerminator([MaxGenerationTerminator(2)])
        result = t.check(generation_id=2)
        assert result.should_stop

    def test_second_terminator_used(self):
        t = CompositeTerminator([
            MaxGenerationTerminator(10),
            NoImprovementTerminator(no_improvement_rounds=1),
        ])
        t.check(0, 0.5)
        result = t.check(1, 0.5)
        assert result.should_stop
