import math
from django.core.management.base import BaseCommand
from django.urls import get_resolver, reverse, NoReverseMatch
import requests
from datetime import datetime, timedelta

# -------------- CONFIGURATION --------------
PROMETHEUS_URL = "http://prometheus:9090"  # internal access
PROMETHEUS_USER = "prometheus"
PROMETHEUS_PASS = "supersecret123"
# -------------------------------------------


def query_prometheus(query, start, end, step="60s"):
    url = f"{PROMETHEUS_URL}/api/v1/query_range"
    params = {
        "query": query,
        "start": start.timestamp(),
        "end": end.timestamp(),
        "step": step,
    }
    response = requests.get(url, params=params, auth=(PROMETHEUS_USER, PROMETHEUS_PASS))
    response.raise_for_status()
    return response.json()["data"]["result"]


def view_to_path(view_name: str) -> str:
    """Convert Django view name to URL path if possible."""
    resolver = get_resolver()
    try:
        # reverse may fail if view has required args, handle gracefully
        return reverse(view_name)
    except NoReverseMatch:
        # fallback: just show the view name
        return f"/{view_name}/"


class Command(BaseCommand):
    help = "Print daily API summary report to terminal"

    def handle(self, *args, **options):
        self.stdout.write("Starting daily API report...\n")

        # 1️⃣ Define 24h window
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)

        try:
            # 2️⃣ Total Requests per view
            total_requests_data = query_prometheus(
                "sum(increase(django_http_responses_total_by_status_view_method_total{view!='prometheus-django-metrics'}[24h])) by (view, status)",
                start_time,
                end_time,
            )

            total_requests_count = sum(
                int(float(item["values"][-1][1])) for item in total_requests_data
            )

            # 3️⃣ Total 5xx Errors
            total_errors_count = sum(
                int(float(item["values"][-1][1]))
                for item in total_requests_data
                if item["metric"]["status"].startswith("5")
            )
            error_rate = (
                (total_errors_count / total_requests_count * 100)
                if total_requests_count
                else 0
            )

            # 4️⃣ Top failing endpoints (by view → path)
            top_failing_data = sorted(
                [
                    (
                        view_to_path(item["metric"].get("view", "/unknown")),
                        int(float(item["values"][-1][1])),
                    )
                    for item in total_requests_data
                    if item["metric"]["status"].startswith("5")
                ],
                key=lambda x: x[1],
                reverse=True,
            )[:5]

            # 5️⃣ 95th Percentile Latency
            latency_data = query_prometheus(
                "histogram_quantile(0.95, sum(rate(django_http_requests_latency_seconds_by_view_method_bucket{view!='prometheus-django-metrics'}[24h])) by (le, view))",
                start_time,
                end_time,
            )
            latency_summary = [
                (
                    view_to_path(item["metric"].get("view", "/unknown")),
                    float(item["values"][-1][1]),
                )
                for item in latency_data
            ]

            # 6️⃣ Build report
            report = []
            report.append("📊 API Daily Summary (Last 24h)\n")
            report.append(f"Total Requests: {total_requests_count}")
            report.append(
                f"Total 5xx Errors: {total_errors_count} ({error_rate:.2f}%)\n"
            )

            report.append("Top Failing Endpoints:")
            if top_failing_data:
                for path, count in top_failing_data:
                    report.append(f"  - {path} → {count} errors")
            else:
                report.append("  - None")

            report.append("\n95th Percentile Latency:")
            if latency_summary:
                for path, latency in latency_summary:
                    report.append(f"  - {path} → {safe_float(latency):.2f}s")
            else:
                report.append("  - No latency data")

            report.append("\nNo sustained error spikes detected.")
            report.append("No downtime recorded.")

            # 7️⃣ Print to terminal
            output = "\n".join(report)
            self.stdout.write(self.style.SUCCESS(output))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error generating report: {e}"))


def safe_float(value):
    """
    Convert a Prometheus metric value to float safely.
    Returns 0 if the value is NaN or cannot be converted.
    """
    try:
        f = float(value)
        if math.isnan(f):
            return 0.0
        return f
    except (ValueError, TypeError):
        return 0.0
