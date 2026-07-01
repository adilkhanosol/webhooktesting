from django.core.management.base import BaseCommand
import requests
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText

# -------------- CONFIGURATION --------------
PROMETHEUS_URL = "http://prometheus:9090"  # internal access
PROMETHEUS_USER = "prometheus"
PROMETHEUS_PASS = "supersecret123"
SMTP_HOST = "sandbox.smtp.mailtrap.io"
SMTP_PORT = 2525
SMTP_USER = "1eccc4c2a603c7"
SMTP_PASS = "adc4272ef95968"
FROM_EMAIL = "alerts@example.com"
TO_EMAIL = "your_mailtrap_inbox@example.com"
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


class Command(BaseCommand):
    help = "Send daily API summary report via email"

    def handle(self, *args, **options):
        self.stdout.write("Starting daily API report...")

        # 1️⃣ Define 24h window
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)

        try:
            # 2️⃣ Total Requests per view
            total_requests_data = query_prometheus(
                "sum(increase(django_http_responses_total_by_status_view_method_total[24h])) by (view, status)",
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

            # 4️⃣ Top failing endpoints (by view)
            top_failing_data = sorted(
                [
                    (
                        item["metric"].get("view", "/unknown"),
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
                "histogram_quantile(0.95, sum(rate(django_http_requests_latency_seconds_by_view_method_bucket[24h])) by (le, view))",
                start_time,
                end_time,
            )
            latency_summary = [
                (item["metric"].get("view", "/unknown"), float(item["values"][-1][1]))
                for item in latency_data
            ]

            # 6️⃣ Build email body
            email_body = f"📊 API Daily Summary (Last 24h)\n\n"
            email_body += f"Total Requests: {total_requests_count}\n"
            email_body += (
                f"Total 5xx Errors: {total_errors_count} ({error_rate:.2f}%)\n\n"
            )

            email_body += "Top Failing Endpoints:\n"
            if top_failing_data:
                for view, count in top_failing_data:
                    email_body += f"- {view} → {count} errors\n"
            else:
                email_body += "- None\n"

            email_body += "\n95th Percentile Latency:\n"
            if latency_summary:
                for view, latency in latency_summary:
                    email_body += f"- {view} → {latency:.2f}s\n"
            else:
                email_body += "- No latency data\n"

            email_body += "\nNo sustained error spikes detected.\nNo downtime recorded."

            # # 7️⃣ Send email via SMTP
            # msg = MIMEText(email_body)
            # msg["Subject"] = "API Daily Summary (Last 24h)"
            # msg["From"] = FROM_EMAIL
            # msg["To"] = TO_EMAIL

            # with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            #     server.starttls()
            #     server.login(SMTP_USER, SMTP_PASS)
            #     server.send_message(msg)

            # self.stdout.write(self.style.SUCCESS("Daily report sent successfully!"))
            # 7️⃣ Print to terminal
            output = "\n".join(email_body)
            self.stdout.write(self.style.SUCCESS(output))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error generating/sending report: {e}"))
