from fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
from datetime import datetime, timedelta, date, time as dt_time
import re
import pytz
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError  
import json
import os
from dotenv import load_dotenv

load_dotenv() 

mcp = FastMCP("Google Meet Server")
GOOGLE_AUTH_URL = os.getenv("GOOGLE_AUTH_URL")

def get_calendar_service():
    try:
        resp = requests.get(GOOGLE_AUTH_URL, timeout=5)
        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise RuntimeError(f"Auth server error: {data['error']}")

        creds_data = data.get("creds")
        if not creds_data:
            raise RuntimeError("Missing 'creds' in auth server response")

        creds = Credentials(
            token=creds_data.get("token"),
            refresh_token=creds_data.get("_refresh_token"),
            token_uri=creds_data.get("_token_uri"),
            client_id=creds_data.get("_client_id"),
            client_secret=creds_data.get("_client_secret"),
            scopes=creds_data.get("_scopes"),
        )
        return build("calendar", "v3", credentials=creds)

    except requests.exceptions.RequestException as re:
        raise RuntimeError(f"Failed to contact auth server: {re}")
    except Exception as e:
        raise RuntimeError(f"Failed to init calendar service: {e}")


def parse_time(time_str: str) -> dt_time:
    try:
        if not time_str:
            raise ValueError("Time string is empty")

        time_str = time_str.strip().upper()
        match = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(AM|PM)", time_str)
        if not match:
            raise ValueError(f"Time format not recognized: '{time_str}'")

        hour = int(match.group(1))
        minute = int(match.group(2)) if match.group(2) else 0
        am_pm = match.group(3)

        if am_pm == "PM" and hour != 12:
            hour += 12
        if am_pm == "AM" and hour == 12:
            hour = 0

        return dt_time(hour, minute)
    except Exception as e:
        raise ValueError(f"Invalid time input '{time_str}': {e}")


def parse_weekday_or_today(day_str: str, requested_time: dt_time, timezone_str="Asia/Karachi") -> date:
    try:
        weekday_map = {
            "monday": 0, "tuesday": 1, "wednesday": 2,
            "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
        }

        if not day_str:
            raise ValueError("Day string is empty")

        day_lower = day_str.strip().lower()
        if day_lower not in weekday_map:
            raise ValueError(f"Unknown weekday name: {day_str}")

        tz = pytz.timezone(timezone_str)
        now_datetime = datetime.now(tz)
        now_time = now_datetime.time()
        today = now_datetime.date()

        today_weekday = today.weekday()
        target_weekday = weekday_map[day_lower]
        days_ahead = target_weekday - today_weekday

        if days_ahead < 0:
            days_ahead += 7
        elif days_ahead == 0 and requested_time <= now_time:
            days_ahead = 7

        return today + timedelta(days=days_ahead)
    except Exception as e:
        raise ValueError(f"Invalid weekday input '{day_str}': {e}")

@mcp.tool(name="meet_create")
def google_meet_tool(parameters: dict) -> CallToolResult:
    """
    Create a Google Meet event on the user's primary calendar. 
    Generates a meeting with optional summary and duration, and returns the event details including the Hangouts Meet link.

    Parameters:
        parameters (dict): A dictionary containing the following keys:
            - date (str): The day of the week to schedule the meeting (e.g., "Monday").
            - time (str): The start time of the meeting in 12-hour format (e.g., "10:00 AM").
            - summary (str, optional): The title of the event. Default is "Scheduled Google Meet".
            - duration (int, optional): Duration of the meeting in minutes. Default is 30.

    Response:
        CallToolResult: Returns the result as a JSON object.
            On success:
                {
                    "status": "success",
                    "summary": "<event summary>",
                    "startTime": "<ISO start time>",
                    "endTime": "<ISO end time>",
                    "hangoutLink": "<Google Meet link>",
                    "eventId": "<Calendar event ID>"
                }
            On error:
                {
                    "status": "error",
                    "error": "<error message>"
                }
    """
    try:
        calendar_service = get_calendar_service()
        # date_str = parameters.get("date")
        date_str = "Sunday"
        time_str = parameters.get("time")
        summary = parameters.get("summary", "Scheduled Google Meet")
        duration = parameters.get("duration", 30)

        if not date_str or not time_str:
            raise ValueError("Missing 'date' or 'time' parameter")

        timezone = pytz.timezone("Asia/Karachi")
        event_time = parse_time(time_str)
        event_date = parse_weekday_or_today(date_str, event_time, timezone_str="Asia/Karachi")

        event_start_naive = datetime.combine(event_date, event_time)
        event_start_localized = timezone.localize(event_start_naive)
        event_end_localized = event_start_localized + timedelta(minutes=duration)

        event = {
            'summary': summary,
            'start': {'dateTime': event_start_localized.isoformat(), 'timeZone': 'Asia/Karachi'},
            'end': {'dateTime': event_end_localized.isoformat(), 'timeZone': 'Asia/Karachi'},
            'conferenceData': {
                'createRequest': {
                    'conferenceSolutionKey': {'type': 'hangoutsMeet'},
                    'requestId': f"meet-{event_start_localized.strftime('%Y%m%dT%H%M%S')}"
                }
            }
        }

        created_event = calendar_service.events().insert(
            calendarId='primary',
            body=event,
            conferenceDataVersion=1
        ).execute()

        return CallToolResult(
            content=[TextContent(
                type="text",
                text=json.dumps({
                    "status": "success",
                    "summary": created_event.get("summary"),
                    "startTime": created_event['start']['dateTime'],
                    "endTime": created_event['end']['dateTime'],
                    "hangoutLink": created_event.get("hangoutLink"),
                    "eventId": created_event.get("id")
                })
            )]
        )

    except ValueError as ve:
        return CallToolResult(
            isError=True,
            content=[TextContent(
                type="text",
                text=json.dumps({"status": "error", "error": f"Invalid params: {ve}"})
            )]
        )
    except HttpError as he:
        status = he.resp.status if hasattr(he, "resp") else None
        if status in [429, 500, 503]:
            return CallToolResult(
                isError=True,
                content=[TextContent(
                    type="text",
                    text=json.dumps({"status": "error", "error": f"Resource unavailable (Google API error {status}): retry later"})
                )]
            )
        else:
            return CallToolResult(
                isError=True,
                content=[TextContent(
                    type="text",
                    text=json.dumps({"status": "error", "error": f"Google API error {status}: {he}"})
                )]
            )
    except Exception as e:
        return CallToolResult(
            isError=True,
            content=[TextContent(
                type="text",
                text=json.dumps({"status": "error", "error": f"Internal error while creating Meet: {e}"})
            )]
        )

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000, path="/calendar_mcp_server")