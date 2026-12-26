
import hashlib
from pathlib import Path


def calculate_file_fingerprint(file_path):
    """
    Calculate SHA-256 fingerprint of a source file.

    Reads the file in chunks to avoid loading
    the entire file into memory.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[1]
    raw_data_dir = project_root / "data" / "raw"

    files = [
        "olist_customers_dataset.csv",
        "olist_orders_dataset.csv",
        "olist_order_payments_dataset.csv",
    ]

    print("\n========== SOURCE FINGERPRINTS ==========")

    for filename in files:

        file_path = raw_data_dir / filename

        fingerprint = calculate_file_fingerprint(
            file_path
        )

        print(f"\nDataset: {filename}")
        print(f"SHA-256: {fingerprint}")
