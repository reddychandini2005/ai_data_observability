
import time

from sqlalchemy.exc import (
    OperationalError,
    InterfaceError,
    TimeoutError as SQLAlchemyTimeoutError,
)


MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2


RETRYABLE_ERRORS = (
    OperationalError,
    InterfaceError,
    SQLAlchemyTimeoutError,
)


def execute_with_retry(operation):
    """
    Execute an operation with controlled retries.

    Retries only transient database errors.
    """

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            print(
                f"Execution attempt {attempt}/{MAX_RETRIES}"
            )

            return operation()

        except RETRYABLE_ERRORS as error:

            print(
                f"Transient database error: {error}"
            )

            if attempt == MAX_RETRIES:
                print("Maximum retry attempts reached.")
                raise

            print(
                f"Retrying in {RETRY_DELAY_SECONDS} seconds..."
            )

            time.sleep(RETRY_DELAY_SECONDS)
