
import pandas as pd


def track_payment_installment_issues(payments):
    """
    Identify payment records with zero, negative,
    or missing installment values.
    """

    issues = payments[
        (payments["payment_installments"] <= 0)
        | payments["payment_installments"].isna()
    ].copy()

    if issues.empty:
        return pd.DataFrame()

    issue_report = pd.DataFrame({
        "dataset": "payments",
        "rule_id": "BUSINESS_PAYMENT_INSTALLMENTS",
        "severity": "WARNING",
        "record_identifier": issues["order_id"],
        "payment_sequential": issues["payment_sequential"],
        "payment_type": issues["payment_type"],
        "actual_value": issues["payment_installments"],
        "payment_value": issues["payment_value"],
        "message": "Zero or invalid installment value requires investigation.",
    })

    return issue_report


def save_issue_report(issue_report, output_path):
    """Save row-level issues without changing source records."""

    if issue_report.empty:
        print("No row-level data quality issues found.")
        return

    issue_report.to_csv(output_path, index=False)

    print("\n========== ROW-LEVEL ISSUE REPORT ==========")
    print(issue_report.to_string(index=False))

    print("\nIssue report saved to:")
    print(output_path)
