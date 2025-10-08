# -*- coding: utf-8 -*-
"""
Local fallback for GoogleDriveManager.
Saves confirmed plans to data/sessions as JSON files.
"""

import os
import json
import uuid
import logging
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)


class GoogleDriveManager:
    """Fallback implementation that persists plans locally.

    Methods mirror the minimal surface used by SessionManager.confirm_plan:
    - generate_unique_id()
    - save_plan_locally(unique_id, vita_avatar, plan_data, form_data)
    """

    def __init__(self, base_dir: str | None = None) -> None:
        root = os.path.dirname(__file__)
        self.base_dir = base_dir or os.path.join(root, "data", "sessions")
        os.makedirs(self.base_dir, exist_ok=True)
        logger.info(f"GoogleDriveManager (local) using directory: {self.base_dir}")

    def generate_unique_id(self) -> str:
        return f"plan_{uuid.uuid4().hex[:8]}_{int(datetime.now().timestamp())}"

    def save_plan_locally(
        self,
        unique_id: str,
        vita_avatar: str,
        plan_data: Dict[str, Any],
        form_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        try:
            record = {
                "id": unique_id,
                "vita_avatar": vita_avatar,
                "saved_at": datetime.now().isoformat(),
                "plan_data": plan_data,
                "form_data": form_data,
            }
            path = os.path.join(self.base_dir, f"{unique_id}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(record, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved confirmed plan locally: {path}")
            return {"success": True, "path": path, "id": unique_id}
        except Exception as e:
            logger.error(f"Local save failed: {e}")
            return {"success": False, "error": str(e)}
