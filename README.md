# SlackOps Agent

AI-powered DevOps incident response for Slack -- built for the Slack Agent Builder Challenge.

## What it does

SlackOps Agent monitors your Slack workspace for incident alerts and responds automatically in under 60 seconds:

1. **Detect** -- watches `#incidents` and `#alerts` channels for keywords (outage, spike, error, degraded)
2. **Analyze** -- Claude Sonnet analyzes severity (P1-P4), identifies the affected service, and selects the right response actions
3. **Act** -- executes MCP tools: search GitHub for related PRs, create a Jira ticket, page the on-call engineer via PagerDuty, update the status page
4. **Respond** -- posts a structured thread reply with all actions taken and links

## Demo (no Slack credentials needed)

```bash
pip install anthropic
python src/slackops_agent.py
```

Output:
```
Alert: API gateway latency spike to 8s (p99) in production
  Severity: P1
  Service:  api-gateway
  [search_github_issues]: Found 2 related PRs: #4521 'Add rate limiting' (merged 2h ago)
  [create_jira_ticket]: Created ticket INC-4821 in Jira
  [page_oncall]: Paged on-call engineer @alice via PagerDuty
  [update_status_page]: Status page updated: 'Investigating API performance issues'
```

## Slack App setup (live mode)

```bash
pip install slack-bolt anthropic

export SLACK_BOT_TOKEN=xoxb-...      # Bot User OAuth Token
export SLACK_APP_TOKEN=xapp-...      # App-Level Token (Socket Mode)
export ANTHROPIC_API_KEY=sk-ant-...  # Anthropic API key

python src/slackops_agent.py
```

The bot responds to:
- `@SlackOps alert: <description>` -- full incident analysis and response
- Any message containing "alert", "incident", "outage", "down", "error", "spike", "degraded" in incident/alert channels

## Architecture

```
Slack Event (alert mention or keyword in #incidents)
    -> Slack Bolt app (Python, Socket Mode)
    -> Claude Sonnet analyzes severity + service
    -> MCP tool selection:
        * search_github_issues  -- find related PRs
        * create_jira_ticket    -- track the incident
        * page_oncall           -- notify engineer via PagerDuty
        * update_status_page    -- external communication
        * resolve_incident      -- close loop when fixed
    -> Structured thread reply in Slack
```

## Agent Type

**Coded Agent** -- the core loop in `src/slackops_agent.py` uses Claude's API directly with structured JSON output. Tool execution is handled by the `execute_tools()` function. The agent decides which tools to invoke and in what order based on the incident analysis -- it is not scripted.

## UiPath Components

Not applicable -- this is a Slack Agent Builder submission. Slack technologies used:
- Slack Bolt (Python) -- event handling and Socket Mode
- Slack Events API -- `app_mention` + message events
- Slack Slash Commands (planned)

## MCP Tools

| Tool | Description |
|---|---|
| `search_github_issues` | Find related PRs and issues by service + keyword |
| `create_jira_ticket` | Create P1-P4 incident ticket in Jira Cloud |
| `page_oncall` | Trigger PagerDuty alert for on-call engineer |
| `update_status_page` | Post status update (Statuspage.io) |
| `resolve_incident` | Close ticket, update status, post summary |

## Example interaction

```
User: @SlackOps alert: checkout service returning 500s for all users

SlackOps: 🚨 P1 Incident Detected
> Service: checkout-service
> Creating Jira ticket, paging on-call, updating status page...

Actions taken:
• Found 1 related PR: #4521 'Add cart session handling' (merged 45m ago)
• Created ticket INC-4822 in Jira
• Paged on-call engineer @bob via PagerDuty
• Status page updated: 'Investigating checkout errors'
```

## Track

**Slack Agent for Organizations** -- enterprise DevOps automation

## Requirements

- Python 3.11+
- `pip install slack-bolt anthropic`
- Slack Developer Program account (free): https://api.slack.com/developer-program
- Anthropic API key
