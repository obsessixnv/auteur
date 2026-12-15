"""Summarize only required tools whose entire passing reports match."""
import json


# Long messages can be moved to a local file the MCP client cannot open.
# This is a threshold for summarization, never a truncation limit.
MCP_SUMMARY_AT = 20_000


def brief_report(report):
    routes=[]
    summarized=False
    for route in report["cases"]:
        if "error" in route:
            routes.append(route)
            continue
        earlier={r["tool"]:r for r in route["before"].get("required",[])}
        same={r["tool"]:len(r["checks"]) for r in route["after"].get("required",[])
              if r["passed"] and r==earlier.get(r["tool"])}
        if not same:
            routes.append(route)
            continue
        summarized=True
        row=dict(route,unchanged_passing_checks=same)
        for side in ("before","after"):
            data=route[side]
            row[side]=dict(data,required=[r for r in data["required"] if r["tool"] not in same])
        routes.append(row)
    if not summarized:
        return report
    return dict(report,cases=routes,
        summary="unchanged_passing_checks counts measurements for identical passing requirements. "
                "Changed and failed requirements are shown in full. Request view=full for all measurements.")


def mcp_text(report,view,compact=brief_report):
    text=json.dumps(report)
    if view is None and len(text)>MCP_SUMMARY_AT:
        summary=compact(report)
        if summary is not report:
            shorter=json.dumps(summary)
            if len(shorter)<len(text):
                return shorter
    return text
