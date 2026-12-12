"""
Standalone CLI runner for scheduled price refreshes (cron / Windows Task Scheduler).

Usage:
    python -m app.providers.run_refresh
"""

from app.core.database import SessionLocal
from app.providers.refresh_service import refresh_prices_from_providers


def main() -> None:
    with SessionLocal() as db:
        result = refresh_prices_from_providers(db)
    print(
        f"[{result.refreshed_at.isoformat()}] Refreshed {result.records_processed} records "
        f"from {result.refreshed_platforms}. Errors: {result.errors or 'None'}"
    )


if __name__ == "__main__":
    main()
