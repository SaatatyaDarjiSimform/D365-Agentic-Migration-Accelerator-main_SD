import os, csv, tempfile, pytest
from pathlib import Path


@pytest.fixture
def csv_directory():
    with tempfile.TemporaryDirectory() as tmpdir:
        # GL Accounts
        with open(os.path.join(tmpdir, "gl_accounts.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["account_code", "account_name", "account_type", "is_active", "balance"])
            for i in range(50):
                w.writerow([f"ACC-{i:04d}", f"Account {i}",
                            "Asset" if i % 3 == 0 else "Liability",
                            "true" if i % 5 != 0 else "false", f"{1000.0 + i * 100:.2f}"])

        # Customers with PII
        with open(os.path.join(tmpdir, "customers.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "customer_code", "name", "email", "phone", "tax_id", "credit_limit", "city", "created_date"])
            for i in range(100):
                w.writerow([i + 1, f"CUST-{i:04d}", f"Customer {i} Inc.",
                            f"contact@customer{i}.com" if i % 3 != 0 else "",
                            f"+1-555-{i:04d}" if i % 2 != 0 else "",
                            f"TAX-{i:06d}" if i % 4 == 0 else "",
                            f"{10000.0 + i * 500:.2f}", f"City {i % 10}",
                            f"2024-01-{(i % 28) + 1:02d}"])

        # Vendors with bank_account PII
        with open(os.path.join(tmpdir, "vendors.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "vendor_code", "name", "email", "bank_account", "payment_terms", "city"])
            for i in range(30):
                w.writerow([i + 1, f"VEND-{i:04d}", f"Vendor {i} LLC",
                            f"ap@vendor{i}.com", f"ACC{i:08d}", "Net30", f"City {i % 5}"])

        # Items
        with open(os.path.join(tmpdir, "items.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "item_code", "item_name", "item_group", "unit_price", "inventory_unit", "is_stocked"])
            for i in range(200):
                w.writerow([i + 1, f"ITEM-{i:05d}", f"Item {i}", f"Group {i % 5}",
                            f"{10.0 + i * 0.5:.2f}", "Each",
                            "true" if i % 10 != 0 else "false"])
        yield tmpdir


@pytest.fixture
def csv_directory_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir