from __future__ import annotations

import csv
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from studio.models import DraftRecord, DraftStatus, Product, utc_now_iso


class QueueStore:
    def __init__(self, products_csv: Path, state_json: Path) -> None:
        self.products_csv = products_csv
        self.state_json = state_json

    def _load_state(self) -> dict[str, Any]:
        if not self.state_json.exists():
            return {"drafts": {}}
        raw = self.state_json.read_text(encoding="utf-8").strip()
        if not raw:
            return {"drafts": {}}
        data = json.loads(raw)
        if "drafts" not in data or not isinstance(data["drafts"], dict):
            data["drafts"] = {}
        return data

    def _save_state(self, state: dict[str, Any]) -> None:
        self.state_json.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.state_json.parent),
            prefix=".state_",
            suffix=".tmp",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(state, handle, ensure_ascii=False, indent=2)
            os.replace(tmp_name, self.state_json)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    def load_products(self) -> list[Product]:
        if not self.products_csv.exists():
            return []
        products: list[Product] = []
        with self.products_csv.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                if not row.get("id") or not row.get("title"):
                    continue
                products.append(Product.from_dict(row))
        return products

    def get_next_unprocessed(self) -> Product | None:
        state = self._load_state()
        tracked_product_ids = {
            draft_data["product"]["id"]
            for draft_data in state["drafts"].values()
            if isinstance(draft_data, dict) and "product" in draft_data
        }
        for product in self.load_products():
            if product.id not in tracked_product_ids:
                return product
        return None

    def save_draft(self, draft: DraftRecord) -> None:
        state = self._load_state()
        draft.updated_at = utc_now_iso()
        state["drafts"][draft.draft_id] = draft.to_dict()
        self._save_state(state)

    def get_draft(self, draft_id: str) -> DraftRecord | None:
        state = self._load_state()
        raw = state["drafts"].get(draft_id)
        if not raw:
            return None
        return DraftRecord.from_dict(raw)

    def transition_status(
        self,
        draft_id: str,
        expected: DraftStatus,
        target: DraftStatus,
        **updates: Any,
    ) -> DraftRecord | None:
        state = self._load_state()
        raw = state["drafts"].get(draft_id)
        if not raw:
            return None
        draft = DraftRecord.from_dict(raw)
        if draft.status != expected:
            return None
        draft.status = target
        for key, value in updates.items():
            if hasattr(draft, key):
                setattr(draft, key, value)
        draft.updated_at = utc_now_iso()
        state["drafts"][draft_id] = draft.to_dict()
        self._save_state(state)
        return draft

    def list_published(self) -> list[DraftRecord]:
        state = self._load_state()
        published = [
            DraftRecord.from_dict(item)
            for item in state["drafts"].values()
            if item.get("status") == "published"
        ]
        published.sort(key=lambda d: d.updated_at, reverse=True)
        return published
