"""Tests for CSV ingestion and validation."""

import pytest

from portfolio_optimizer.core.config import MAX_ASSETS, MAX_OBSERVATIONS
from portfolio_optimizer.services.csv_ingestion import DataValidationError, load_returns_csv


def test_loads_valid_wide_csv() -> None:
    frame = load_returns_csv(b"date,asset_a,asset_b\n2025-01-01,0.01,0.02\n2025-01-02,-0.01,0.03\n")
    assert list(frame.columns) == ["asset_a", "asset_b"]
    assert len(frame) == 2


def test_normalizes_headers_and_accepts_utf8_bom() -> None:
    csv_text = "\ufeffdate, asset_a ,asset_b\n2025-01-01,0.01,0.02\n2025-01-02,-0.01,0.03\n"
    content = csv_text.encode("utf-8")
    frame = load_returns_csv(content)
    assert list(frame.columns) == ["asset_a", "asset_b"]


def test_rejects_csv_with_too_many_assets_before_parsing_rows() -> None:
    columns = [f"asset_{index}" for index in range(MAX_ASSETS + 1)]
    content = (",".join(columns) + "\n" + ",".join(["0.01"] * len(columns)) + "\n").encode()

    with pytest.raises(DataValidationError, match="assets"):
        load_returns_csv(content)


def test_rejects_csv_with_too_many_observations() -> None:
    rows = ["date,asset_a,asset_b"]
    rows.extend(
        f"2025-01-{(index % 28) + 1:02d}T00:{(index // 28) % 60:02d}:00Z,"
        f"{index / 100_000:.6f},{index / 200_000:.6f}"
        for index in range(MAX_OBSERVATIONS + 1)
    )
    content = ("\n".join(rows) + "\n").encode()

    with pytest.raises(DataValidationError, match="observations"):
        load_returns_csv(content)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"asset_a,asset_b\n0.01,0.02\n",
        b"date,asset_a,asset_b\n2025-01-01,,0.02\n2025-01-02,0.01,0.03\n",
        b"date,asset_a,asset_b\ninvalid,0.01,0.02\n2025-01-02,0.02,0.03\n",
        b"date,asset_a,asset_b\n2025-01-01,-1.0,0.02\n2025-01-02,0.02,0.03\n",
        b"date,asset_a,asset_a\n2025-01-01,0.01,0.02\n2025-01-02,0.02,0.03\n",
        b"date,asset_a, asset_a \n2025-01-01,0.01,0.02\n2025-01-02,0.02,0.03\n",
        b"date,,asset_b\n2025-01-01,0.01,0.02\n2025-01-02,0.02,0.03\n",
    ],
)
def test_rejects_invalid_csv(content: bytes) -> None:
    with pytest.raises(DataValidationError):
        load_returns_csv(content)
