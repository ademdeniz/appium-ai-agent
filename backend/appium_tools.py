"""
Appium tool implementations for the QA agent.

These functions are called when Claude invokes a tool during its
reasoning loop. Each tool connects to the Appium server, performs
an action or captures state, and returns structured data for Claude
to reason about.

Tools:
  get_screen_state   — accessibility tree + visible elements
  take_screenshot    — base64 PNG of current screen
  get_device_logs    — recent logcat / system logs
  run_appium_action  — tap, type, swipe, back, etc.
"""

import base64
import json
import os
from typing import Any

from appium import webdriver
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

APPIUM_URL = os.getenv("APPIUM_SERVER_URL", "http://127.0.0.1:4723")

# Shared driver instance reused across tool calls within one session
_driver: webdriver.Remote | None = None


def _get_driver() -> webdriver.Remote:
    global _driver
    if _driver is None:
        raise RuntimeError(
            "No Appium session active. Call init_session() before using tools."
        )
    return _driver


def init_session(caps: dict) -> None:
    """Start an Appium session with the given capabilities."""
    global _driver
    from appium.options import AppiumOptions
    options = AppiumOptions()
    options.load_capabilities(caps)
    _driver = webdriver.Remote(APPIUM_URL, options=options)


def quit_session() -> None:
    global _driver
    if _driver:
        try:
            _driver.quit()
        except Exception:
            pass
        _driver = None


# ---------------------------------------------------------------------------
# Tool: get_screen_state
# ---------------------------------------------------------------------------
def get_screen_state(args: dict) -> dict:
    """
    Return the current screen's accessibility tree and visible elements.
    Claude uses this to understand what's on screen before taking action.
    """
    driver = _get_driver()
    try:
        page_source = driver.page_source
        # Parse element tree for key interactive elements
        from xml.etree import ElementTree as ET
        root = ET.fromstring(page_source)

        elements = []
        for el in root.iter():
            attrs = el.attrib
            if not attrs:
                continue
            element_info = {
                k: attrs[k] for k in
                ("class", "resource-id", "text", "content-desc",
                 "clickable", "enabled", "bounds")
                if k in attrs
            }
            if element_info.get("text") or element_info.get("content-desc"):
                elements.append(element_info)

        return {
            "element_count": len(elements),
            "elements": elements[:50],  # cap at 50 for token efficiency
            "current_activity": getattr(driver, "current_activity", None),
            "current_package": getattr(driver, "current_package", None),
        }
    except Exception as e:
        return {"error": str(e), "raw_source_length": len(driver.page_source)}


# ---------------------------------------------------------------------------
# Tool: take_screenshot
# ---------------------------------------------------------------------------
def take_screenshot(args: dict) -> dict:
    """
    Capture the current screen as a base64-encoded PNG.
    Claude uses this to visually verify UI state.
    """
    driver = _get_driver()
    png_bytes = driver.get_screenshot_as_png()
    b64 = base64.b64encode(png_bytes).decode("utf-8")
    return {
        "screenshot_base64": b64,
        "size_bytes": len(png_bytes),
        "format": "png",
    }


# ---------------------------------------------------------------------------
# Tool: get_device_logs
# ---------------------------------------------------------------------------
def get_device_logs(args: dict) -> dict:
    """
    Fetch recent device logs (logcat on Android, system on iOS).
    Claude uses this to diagnose crash messages or unexpected state.
    """
    driver = _get_driver()
    log_type = args.get("log_type", "logcat")
    max_lines = args.get("max_lines", 100)

    try:
        logs = driver.get_log(log_type)
        recent = logs[-max_lines:]
        formatted = [
            {"level": entry.get("level"), "message": entry.get("message", "")[:300]}
            for entry in recent
        ]
        errors = [e for e in formatted if e["level"] in ("ERROR", "FATAL", "CRASH")]
        return {
            "total_lines": len(logs),
            "returned_lines": len(formatted),
            "error_count": len(errors),
            "recent_errors": errors[:10],
            "logs": formatted,
        }
    except Exception as e:
        return {"error": str(e), "log_type": log_type}


# ---------------------------------------------------------------------------
# Tool: run_appium_action
# ---------------------------------------------------------------------------
def run_appium_action(args: dict) -> dict:
    """
    Perform a UI action: tap, type, swipe, scroll, back, or find_element.

    Args:
      action: "tap" | "type" | "swipe" | "scroll" | "back" | "find_element"
      selector_type: "accessibility_id" | "id" | "xpath" | "class_name"
      selector_value: the locator value
      text: text to type (for "type" action)
      direction: "up" | "down" | "left" | "right" (for swipe/scroll)
    """
    driver = _get_driver()
    action = args.get("action", "tap")
    wait = WebDriverWait(driver, 10)

    try:
        if action == "back":
            driver.back()
            return {"success": True, "action": "back"}

        if action in ("tap", "type", "find_element"):
            selector_type = args.get("selector_type", "accessibility_id")
            selector_value = args.get("selector_value", "")

            by_map = {
                "accessibility_id": AppiumBy.ACCESSIBILITY_ID,
                "id":               AppiumBy.ID,
                "xpath":            AppiumBy.XPATH,
                "class_name":       AppiumBy.CLASS_NAME,
            }
            by = by_map.get(selector_type, AppiumBy.ACCESSIBILITY_ID)

            element = wait.until(EC.presence_of_element_located((by, selector_value)))

            if action == "tap":
                element.click()
                return {"success": True, "action": "tap", "selector": selector_value}

            if action == "type":
                element.clear()
                element.send_keys(args.get("text", ""))
                return {"success": True, "action": "type", "text": args.get("text")}

            if action == "find_element":
                return {
                    "success": True,
                    "found": True,
                    "text": element.text,
                    "enabled": element.is_enabled(),
                    "displayed": element.is_displayed(),
                }

        if action in ("swipe", "scroll"):
            direction = args.get("direction", "up")
            size = driver.get_window_size()
            w, h = size["width"], size["height"]
            cx = w // 2

            swipe_map = {
                "up":    (cx, int(h * 0.7), cx, int(h * 0.3)),
                "down":  (cx, int(h * 0.3), cx, int(h * 0.7)),
                "left":  (int(w * 0.8), h // 2, int(w * 0.2), h // 2),
                "right": (int(w * 0.2), h // 2, int(w * 0.8), h // 2),
            }
            coords = swipe_map.get(direction, swipe_map["up"])
            driver.swipe(*coords, duration=500)
            return {"success": True, "action": action, "direction": direction}

        return {"error": f"Unknown action: {action}"}

    except Exception as e:
        return {"success": False, "action": action, "error": str(e)}


# ---------------------------------------------------------------------------
# Tool registry — maps tool name → function
# ---------------------------------------------------------------------------
TOOLS = {
    "get_screen_state":  get_screen_state,
    "take_screenshot":   take_screenshot,
    "get_device_logs":   get_device_logs,
    "run_appium_action": run_appium_action,
}

# ---------------------------------------------------------------------------
# Tool schemas for the Anthropic API
# ---------------------------------------------------------------------------
TOOL_SCHEMAS = [
    {
        "name": "get_screen_state",
        "description": "Get the current state of the mobile screen — accessibility tree, visible elements, current activity. Use this first to understand what is on screen.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "take_screenshot",
        "description": "Capture the current mobile screen as a base64-encoded PNG. Use to visually verify UI state or inspect elements that aren't in the accessibility tree.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_device_logs",
        "description": "Fetch recent device logs (logcat/system). Use when a test fails unexpectedly to look for crash messages, exceptions, or API errors.",
        "input_schema": {
            "type": "object",
            "properties": {
                "log_type": {
                    "type": "string",
                    "enum": ["logcat", "syslog", "crashlog"],
                    "description": "Type of logs to fetch (default: logcat for Android, syslog for iOS)",
                },
                "max_lines": {
                    "type": "integer",
                    "description": "Maximum number of log lines to return (default: 100)",
                },
            },
        },
    },
    {
        "name": "run_appium_action",
        "description": "Perform a UI action on the mobile device: tap an element, type text, swipe, scroll, or press back.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["tap", "type", "swipe", "scroll", "back", "find_element"],
                },
                "selector_type": {
                    "type": "string",
                    "enum": ["accessibility_id", "id", "xpath", "class_name"],
                },
                "selector_value": {"type": "string"},
                "text":           {"type": "string"},
                "direction":      {"type": "string", "enum": ["up", "down", "left", "right"]},
            },
            "required": ["action"],
        },
    },
]
