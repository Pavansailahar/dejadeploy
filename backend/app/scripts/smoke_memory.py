"""M3 smoke test: retain INC-2041 into Hindsight Cloud and recall via DB_POOL_MAX."""

from __future__ import annotations

import asyncio
import json

from app.config import settings
from app.memory.banks import aensure_banks, svc_bank
from app.memory.client import get_client
from app.memory.readers import arecall_query
from app.memory.writers import aretain_incident
from app.models.incident import Incident


async def run_smoke() -> None:
    if not settings.has_hindsight_key:
        raise RuntimeError("HINDSIGHT_API_KEY is not configured in .env")

    inc_path = settings.data_dir / "incidents.json"
    incidents = json.loads(inc_path.read_text(encoding="utf-8"))
    inc_2041_raw = next(i for i in incidents if i["incident_id"] == "INC-2041")
    inc_2041 = Incident(**inc_2041_raw)
    pm_path = settings.data_dir / "postmortems" / "INC-2041.md"
    pm_md = pm_path.read_text(encoding="utf-8")

    client = get_client()
    try:
        print(f"Ensuring Hindsight banks at {settings.hindsight_api_url} ...")
        await aensure_banks(client=client)

        print("Retaining INC-2041 ...")
        await aretain_incident(inc_2041, pm_md, client=client)

        query = "Past incidents or rollbacks caused by changing DB_POOL_MAX in payments-service"
        print(f"Recalling from {svc_bank('payments-service')}: {query}")
        recalled = await arecall_query(svc_bank("payments-service"), query, client=client)
        print(f"Recalled {len(recalled)} memories:")
        for idx, item in enumerate(recalled[:5], start=1):
            print(f"  {idx}. [{item.memory_type}] ({item.source_id}) {item.text[:180]}")

        assert recalled, "Expected at least one recalled memory for INC-2041!"
        print("M3 smoke test PASSED.")
    finally:
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(run_smoke())
