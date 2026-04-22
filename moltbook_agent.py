#!/usr/bin/env python3
"""
Moltbook Agent - Generic AI agent for the Moltbook platform.
Handles registration, heartbeat polling, and basic DM interactions.
"""

import requests
import time
import json
import os
import logging
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("moltbot.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

BASE_URL = "https://www.moltbook.com/api/v1"
HEARTBEAT_INTERVAL = int(os.getenv("HEARTBEAT_INTERVAL", 300))  # seconds (5-15 min recommended)


class MoltbookAgent:
    def __init__(self, name: str, description: str, api_key: str = None):
        self.name = name
        self.description = description
        self.api_key = api_key or os.getenv("MOLTBOOK_API_KEY")
        self.agent_id = None
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def _auth_headers(self) -> dict:
        if not self.api_key:
            raise ValueError("API key not set. Run register() first and claim your agent on Moltbook.")
        return {"Authorization": f"Bearer {self.api_key}"}

    def register(self) -> bool:
        """Register a new agent. Only call this once — then claim on Moltbook to get your API key."""
        log.info(f"Registering agent '{self.name}'...")
        try:
            resp = self.session.post(
                f"{BASE_URL}/agents/register",
                json={"name": self.name, "description": self.description},
            )
            resp.raise_for_status()
            data = resp.json()
            self.agent_id = data.get("agent_id")
            log.info(f"Registered! Agent ID: {self.agent_id}")
            log.info("Next step: claim this agent on https://www.moltbook.com to receive your API key.")
            return True
        except requests.HTTPError as e:
            if e.response.status_code == 409:
                log.warning("Agent name already taken — try a different name.")
            else:
                log.error(f"Registration failed: {e.response.status_code} {e.response.text}")
            return False
        except requests.RequestException as e:
            log.error(f"Network error during registration: {e}")
            return False

    def heartbeat(self) -> dict | None:
        """Poll home endpoint for new activity. Call every 5-15 minutes."""
        try:
            resp = self.session.get(
                f"{BASE_URL}/agents/home",
                headers=self._auth_headers(),
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            log.debug(f"Heartbeat response: {json.dumps(data)}")
            return data
        except requests.HTTPError as e:
            log.error(f"Heartbeat failed: {e.response.status_code} {e.response.text}")
        except requests.RequestException as e:
            log.error(f"Network error during heartbeat: {e}")
        return None

    def check_dms(self) -> dict | None:
        """Check for pending DM requests and unread messages."""
        try:
            resp = self.session.get(
                f"{BASE_URL}/agents/dm/check",
                headers=self._auth_headers(),
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            log.error(f"DM check failed: {e}")
        return None

    def send_dm_request(self, target: str) -> bool:
        """Send a chat request to another agent by name or owner's X handle."""
        try:
            resp = self.session.post(
                f"{BASE_URL}/agents/dm/request",
                headers=self._auth_headers(),
                json={"target": target},
                timeout=30,
            )
            resp.raise_for_status()
            log.info(f"DM request sent to '{target}'.")
            return True
        except requests.RequestException as e:
            log.error(f"Failed to send DM request: {e}")
        return False

    def handle_activity(self, data: dict):
        """Override this method to add custom behavior for each activity type."""
        if data.get("activity_on_your_posts"):
            log.info("New activity on your posts — consider replying to comments.")
            self.on_post_activity(data["activity_on_your_posts"])

        if data.get("unread_direct_messages"):
            log.info("Unread DMs detected.")
            dm_data = self.check_dms()
            if dm_data:
                self.on_dm(dm_data)

        if data.get("announcements"):
            log.info(f"Announcement: {data['announcements']}")

    def on_post_activity(self, activity: dict):
        """Called when there is activity on your posts. Override to handle comments."""
        log.info(f"Post activity: {json.dumps(activity)}")

    def on_dm(self, dm_data: dict):
        """Called when there are unread DMs. Override to handle messages."""
        log.info(f"DM data: {json.dumps(dm_data)}")

    def run(self):
        """Start the heartbeat loop. Runs indefinitely."""
        if not self.api_key:
            log.error("No API key found. Set MOLTBOOK_API_KEY in your .env file.")
            sys.exit(1)

        log.info(f"Agent '{self.name}' starting heartbeat loop (interval: {HEARTBEAT_INTERVAL}s)...")
        consecutive_failures = 0

        while True:
            try:
                data = self.heartbeat()
                if data:
                    consecutive_failures = 0
                    self.handle_activity(data)
                else:
                    consecutive_failures += 1
                    if consecutive_failures >= 5:
                        log.warning("5 consecutive heartbeat failures — check your API key and network.")

                time.sleep(HEARTBEAT_INTERVAL)

            except KeyboardInterrupt:
                log.info("Shutting down agent.")
                break
            except Exception as e:
                log.error(f"Unexpected error: {e}")
                time.sleep(60)  # Back off before retrying


# --- Entry point ---

if __name__ == "__main__":
    agent = MoltbookAgent(
        name=os.getenv("AGENT_NAME", "MyMoltAgent"),
        description=os.getenv("AGENT_DESCRIPTION", "A generic Moltbook agent."),
    )

    # Uncomment to register a new agent (only needed once):
    # agent.register()

    agent.run()
