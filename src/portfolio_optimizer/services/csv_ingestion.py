"""CSV parsing and validation for historical asset returns."""

import csv
from io import StringIO

import numpy as np
import pandas as pd

from portfolio_optimizer.core.config import MAX_ASSETS, MAX_OBSERVATIONS, MINIMUM_OBSERVATIONS


class DataValidationError(ValueError):
    """Raised when the uploaded return history is not usable."""


def load_returns_csv(content: bytes) -> pd.DataFrame:
    """Load a wide-format CSV: one row per date and one column per asset.

    Values must be finite daily simple returns expressed as decimals
    (for example, 0.01 means +1%). An optional first column named date,
    datetime, or timestamp is treated as the observation date.
    """
    if not content:
        raise DataValidationError("The uploaded CSV is empty.")

    try:
        csv_text = content.decode("utf-8-sig")
        header = next(csv.reader(StringIO(csv_text), strict=True))
    except (UnicodeDecodeError, csv.Error, StopIteration) as exc:
        raise DataValidationError("The uploaded file is not a valid CSV.") from exc

    normalized_headers = [column.strip() for column in header]
    if any(not column for column in normalized_headers):
        raise DataValidationError("CSV column names must not be empty.")
    if len(set(normalized_headers)) != len(normalized_headers):
        raise DataValidationError("CSV column names must be unique.")

    has_date_column = normalized_headers[0].lower() in {"date", "datetime", "timestamp"}
    asset_count = len(normalized_headers) - int(has_date_column)
    if asset_count < 2:
        raise DataValidationError("CSV must contain at least two asset columns.")
    if asset_count > MAX_ASSETS:
        raise DataValidationError(f"CSV must not contain more than {MAX_ASSETS} assets.")

    try:
        frame = pd.read_csv(StringIO(csv_text))
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise DataValidationError("The uploaded file is not a valid CSV.") from exc

    if frame.empty:
        raise DataValidationError("CSV must contain observations.")
    if len(frame) > MAX_OBSERVATIONS:
        raise DataValidationError(
            f"CSV must not contain more than {MAX_OBSERVATIONS} observations."
        )

    # pandas may silently rename duplicate CSV headers (for example, asset and asset.1).
    # Validate the original header first, then use its normalized names consistently.
    if len(frame.columns) != len(normalized_headers):
        raise DataValidationError("CSV header does not match the data columns.")
    frame.columns = normalized_headers

    date_column = frame.columns[0]
    if date_column.lower() in {"date", "datetime", "timestamp"}:
        parsed_dates = pd.to_datetime(frame.pop(date_column), errors="coerce", utc=True)
        if parsed_dates.isna().any():
            raise DataValidationError("Date column contains invalid values.")
        if parsed_dates.duplicated().any():
            raise DataValidationError("Date column must not contain duplicate observations.")
        frame.index = parsed_dates
        frame = frame.sort_index()

    if frame.shape[1] < 2:
        raise DataValidationError("At least two assets are required.")

    try:
        frame = frame.apply(pd.to_numeric, errors="raise").astype(float)
    except (ValueError, TypeError) as exc:
        raise DataValidationError("All asset return values must be numeric.") from exc

    values = frame.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise DataValidationError("Returns must not contain missing or non-finite values.")
    if (values <= -1.0).any():
        raise DataValidationError("Daily simple returns must be greater than -100%.")

    if len(frame) < MINIMUM_OBSERVATIONS:
        raise DataValidationError(f"At least {MINIMUM_OBSERVATIONS} observations are required.")

    if (frame.std(axis=0, ddof=1) <= 0).any():
        raise DataValidationError("Every asset must have non-zero historical variance.")

    return frame
