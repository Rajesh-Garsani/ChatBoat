import os
from locust import HttpUser, between, task

TOKEN = os.getenv("LOADTEST_TOKEN", "")


class SearchUser(HttpUser):
    wait_time = between(0.2, 1.5)

    @task(4)
    def search(self) -> None:
        self.client.get("/api/v1/search?q=python&size=10", headers={"Authorization": f"Bearer {TOKEN}"})

    @task(1)
    def stats(self) -> None:
        self.client.get("/api/v1/monitoring/stats", headers={"Authorization": f"Bearer {TOKEN}"})
