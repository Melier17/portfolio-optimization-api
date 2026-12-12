"""CSV parsing and validation for historical asset returns."""

from io import BytesIO

import numpy as np
import pandas as pd

from portfolio_optimizer.core.config import MINIMUM_OBSERVATIONS


class DataValidationError(ValueError):
    """Raised when the uploaded return history is not usable."""


def load_returns_csv(content: bytes) -> pd.DataFrame:
    """Load a wide-format CSV: one row per date and one column per asset.

    Values must be finite daily simple returns expressed as decimals
    (for example, 0.01 means +1%). An optional first column named date
    or datetime is treated as the observation date.
    """
    if not content:
        raise DataValidationError("The uploaded CSV is empty.")

    try:
        frame = pd.read_csv(BytesIO(content))
    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise DataValidationError("The uploaded file is not a valid CSV.") from exc

    if frame.empty or frame.shape[1] < 2:
        raise DataValidationError("CSV must contain at least two asset columns and observations.")

    date_column = frame.columns[0]
    if str(date_column).strip().lower() in {"date", "datetime", "timestamp"}:
        parsed_dates = pd.to_datetime(frame.pop(date_column), errors="coerce", utc=True)
        if parsed_dates.isna().any():
            raise DataValidationError("Date column contains invalid values.")
        if parsed_dates.duplicated().any():
            raise DataValidationError("Date column must not contain duplicate observations.")
        frame.index = parsed_dates
        frame = frame.sort_index()

    frame.columns = [str(column).strip() for column in frame.columns]
    if any(not column for column in frame.columns):
        raise DataValidationError("Asset names must not be empty.")
    if len(set(frame.columns)) != len(frame.columns):
        raise DataValidationError("Asset names must be unique.")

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
        raise DataValidationError(
            f"At least {MINIMUM_OBSERVATIONS} observations are required."
        )

    if (frame.std(axis=0, ddof=1) <= 0).any():
        raise DataValidationError("Every asset must have non-zero historical variance.")

    return frame
