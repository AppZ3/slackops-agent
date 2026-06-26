"""
SlackOps Agent -- AI-powered DevOps incident response for Slack.
Uses Claude API + MCP tools to automate incident handling.

Requirements:
  pip install slack-bolt anthropic

Env vars:
  SLACK_BOT_TOKEN: Bot User OAuth Token (xoxb-...)
  SLACK_APP_TOKEN: App-Level Token for Socket Mode (xapp-...)
  ANTHROPIC_API_KEY: Anthropic API key
"""

import os
import json
import re

MOCK_TOOLS = {
    "search_github_issues": {
        "description": "Search GitHub issues and PRs related to a service or error",
        "parameters": {"service": "string", "error_keyword": "string"}
    },
    "create_jira_ticket": {
        "description": "Create a Jira incident ticket",
        "parameters": {"summary": "string", "description": "string", "priority": "string"}
    },
    "page_oncall": {
        "description": "Page the on-call engineer via PagerDuty",
        "parameters": {"service": "string", "message": "string"}
    },
    "update_status_page": {
        "description": "Post an update to the status page",
        "parameters": {"message": "string", "status": "investigating|identified|monitoring|resolved"}
    },
    "resolve_incident": {
        "description": "Resolve an incident: close Jira ticket, update status page, post summary",
        "parameters": {"ticket_id": "string", "resolution": "string"}
    }
}

SYSTEM_PROMPT = f"""You are SlackOps Agent, an AI-powered DevOps incident response assistant.

When an alert or incident is reported in Slack, you:
1. Analyze the severity and affected service
2. Search for related GitHub issues/PRs
3. Create a Jira incident ticket
4. Page the on-call engineer if P1/P2
5. Update the status page

Available MCP tools:
{json.dumps(MOCK_TOOLS, indent=2)}

Respond with ONLY this JSON (no markdown):
{{
  "severity": "P1|P2|P3|P4",
  "service": "detected service name",
  "summary": "one-line incident description",
  "actions": [
    {{"tool": "tool_name", "params": {{"key": "value"}}, "reason": "why"}}
  ],
  "slack_response": "human-readable response to post in Slack"
}}

P1 = customer impact, P2 = degraded, P3 = minor, P4 = informational."""


def analyze_incident(message: str) -> dict:
    """Use Claude to analyze a Slack incident message and determine response actions."""
    try:
        import anthropic
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Incident reported: {message}"}]
        )
        text = response.content[0].text
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        return json.loads(text)
    except ImportError:
        return _mock_analysis(message)
    except Exception as e:
        if "api_key" in str(e).lower() or "authentication" in str(e).lower() or not os.environ.get("ANTHROPIC_API_KEY"):
            return _mock_analysis(message)
        return {"error": str(e), "slack_response": f"Analysis failed: {e}"}


def _mock_analysis(message: str) -> dict:
    """Mock analysis for demo without API key."""
    is_p1 = any(w in message.lower() for w in ["down", "outage", "critical", "spike", "100%"])
    severity = "P1" if is_p1 else "P2"
    return {
        "severity": severity,
        "service": "api-gateway",
        "summary": "API gateway performance degradation",
        "actions": [
            {"tool": "search_github_issues", "params": {"service": "api-gateway", "error_keyword": "latency"}, "reason": "find related PRs"},
            {"tool": "create_jira_ticket", "params": {"summary": "INC: API performance issue", "description": message, "priority": severity}, "reason": "track incident"},
            {"tool": "page_oncall", "params": {"service": "api-gateway", "message": f"{severity}: {message}"}, "reason": "notify team"},
            {"tool": "update_status_page", "params": {"message": "Investigating API performance issues", "status": "investigating"}, "reason": "communicate externally"},
        ],
        "slack_response": f"*{severity} Incident Detected* :alert:\n>Service: api-gateway\n>Creating Jira ticket, paging on-call, updating status page...",
    }


def execute_tools(actions: list) -> list:
    """Execute MCP tool calls (currently mocked for demo)."""
    results = []
    for action in actions:
        tool = action["tool"]
        params = action.get("params", {})
        mock_results = {
            "search_github_issues": "Found 2 related PRs: #4521 'Add rate limiting' (merged 2h ago), #4489 'Upgrade nginx' (merged yesterday)",
            "create_jira_ticket": f"Created ticket INC-{abs(hash(str(params))) % 9000 + 1000} in Jira",
            "page_oncall": "Paged on-call engineer @alice via PagerDuty",
            "update_status_page": f"Status page updated: '{params.get('message', 'Update posted')}'",
            "resolve_incident": f"Resolved {params.get('ticket_id', 'INC-????')}: closed, status updated",
        }
        results.append({"tool": tool, "result": mock_results.get(tool, f"Executed {tool}")})
    return results


def build_slack_app():
    """Build and return the Slack Bolt app with all handlers registered."""
    from slack_bolt import App
    token = os.environ.get("SLACK_BOT_TOKEN")
    if not token:
        raise RuntimeError("SLACK_BOT_TOKEN not set")

    app = App(token=token)

    @app.event("app_mention")
    def handle_mention(event, say):
        message = re.sub(r"<@[A-Z0-9]+>", "", event["text"]).strip()
        if not message:
            say("Hi! I monitor incidents. Try: `@SlackOps alert: [describe the issue]`")
            return

        analysis = analyze_incident(message)
        if "error" in analysis:
            say(f":warning: Analysis error: {analysis['error']}")
            return

        severity_emoji = {"P1": ":rotating_light:", "P2": ":warning:", "P3": ":information_source:", "P4": ":white_check_mark:"}.get(analysis.get("severity", "P3"), ":information_source:")
        say(f"{severity_emoji} {analysis.get('slack_response', 'Analyzing...')}")

        if analysis.get("actions"):
            results = execute_tools(analysis["actions"])
            say("*Actions taken:*\n" + "\n".join(f"• {r['result']}" for r in results))

    @app.message(re.compile(r"(alert|incident|outage|down|error|spike|degraded)", re.IGNORECASE))
    def handle_alert_keyword(message, say):
        channel = message.get("channel", "")
        if message.get("channel_type") == "channel" and ("incident" in channel.lower() or "alert" in channel.lower()):
            analysis = analyze_incident(message["text"])
            say(thread_ts=message["ts"], text=analysis.get("slack_response", "Detected alert -- analyzing..."))

    return app


def run_demo():
    """Run a standalone demo without real Slack credentials."""
    print("SlackOps Agent -- Demo Mode (no Slack credentials needed)")
    print("=" * 60)
    test_alerts = [
        "alert: API gateway latency spike to 8s (p99) in production",
        "warning: database connection pool at 95% capacity",
        "outage: checkout service returning 500 errors for all users",
    ]
    for alert in test_alerts:
        print(f"\nAlert: {alert}")
        analysis = analyze_incident(alert)
        print(f"  Severity: {analysis.get('severity')}")
        print(f"  Service:  {analysis.get('service')}")
        if analysis.get("actions"):
            results = execute_tools(analysis["actions"])
            for r in results:
                print(f"  [{r['tool']}]: {r['result']}")
    print("\nDemo complete. Set SLACK_BOT_TOKEN to run live.")


if __name__ == "__main__":
    if os.environ.get("SLACK_BOT_TOKEN"):
        from slack_bolt.adapter.socket_mode import SocketModeHandler
        app = build_slack_app()
        handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
        print("SlackOps Agent starting...")
        handler.start()
    else:
        run_demo()
