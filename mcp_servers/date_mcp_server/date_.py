from fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
from dateparser.search import search_dates
import re
import json
from datetime import time

mcp = FastMCP("Date MCP Server")

def clean_output(parsed_json):
    """
    Remove fractional seconds from time strings and clean datetime entries,
    including nested datetime objects inside ranges.
    """
    try:
        data = json.loads(parsed_json)

        def clean_item(item):
            if "time" in item and item["time"]:
                item["time"] = item["time"].split(".")[0]

        if "results" in data:
            for item in data["results"]:
                clean_item(item)
                for key in item:
                    if isinstance(item[key], list):
                        for subitem in item[key]:
                            if isinstance(subitem, dict):
                                clean_item(subitem)

        return json.dumps(data, indent=2)
    except Exception:
        return parsed_json

@mcp.tool(name="date_extract")
def extract_datetime(text: str) -> CallToolResult:
    try:
        if not text or not text.strip():
            return CallToolResult(content=[TextContent(
                type="text",
                text=json.dumps({
                    "status": "error",
                    "results": [],
                    "message": "Input text is empty"
                })
            )])

        results_list = []

        range_match = re.search(r"(from|between)\s+(.*?)\s+(to|and)\s+(.*)", text, re.IGNORECASE)
        range_found = False
        if range_match:
            start_text = range_match.group(2)
            end_text = range_match.group(4)

            start_results = search_dates(start_text, settings={"PREFER_DATES_FROM": "future"})
            end_results = search_dates(end_text, settings={"PREFER_DATES_FROM": "future"})

            if start_results and end_results:
                start_dt = start_results[0][1].replace(hour=0, minute=0, second=0, microsecond=0)
                end_dt = end_results[0][1].replace(hour=0, minute=0, second=0, microsecond=0)

                results_list.append({
                    "type": "range",
                    "start_date": start_dt.date().isoformat(),
                    "end_date": end_dt.date().isoformat(),
                    "text": f"{start_text} to {end_text}"
                })
                range_found = True  

        or_parts = re.split(r"\s+or\s+", text, flags=re.IGNORECASE)

        common_time = None
        time_match = re.search(r"at\s+(\d{1,2}(:\d{2})?\s*(am|pm)?)", text, re.IGNORECASE)
        if time_match:
            time_str = time_match.group(1)
            time_dt = search_dates(time_str, settings={"PREFER_DATES_FROM": "future"})
            if time_dt:
                common_time = time_dt[0][1].time()

        for part in or_parts:
            if range_found and re.search(r"(from|between)\s+(.*?)\s+(to|and)\s+(.*)", part, re.IGNORECASE):
                continue

            matches = search_dates(part, settings={"PREFER_DATES_FROM": "future"})
            if matches:
                for phrase, dt in matches:
                    dt_time = dt.time() if (dt.hour != 0 or dt.minute != 0 or dt.second != 0) else (common_time or time(0,0,0))
                    results_list.append({
                        "type": "datetime",
                        "text": phrase,
                        "date": dt.date().isoformat(),
                        "time": dt_time.isoformat()
                    })

        if not results_list:
            return CallToolResult(content=[TextContent(
                type="text",
                text=json.dumps({
                    "status": "error",
                    "results": [],
                    "message": "Could not parse any date/time"
                })
            )])

        final_output = clean_output(json.dumps({
            "status": "success",
            "results": results_list
        }, indent=2))

        return CallToolResult(content=[TextContent(type="text", text=final_output)])

    except Exception as e:
        return CallToolResult(content=[TextContent(
            type="text",
            text=json.dumps({
                "status": "error",
                "results": [],
                "message": f"Date/time extraction failed: {str(e)}"
            })
        )])

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8006, path="/date_mcp_server")