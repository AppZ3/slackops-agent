# Slack Agent Builder Challenge -- Strategy

**Prize:** $8k first place per track | Total pool: $42k
**Deadline:** July 13, 2026 @ 5:00pm PDT (20 days)
**Eligibility:** AU explicitly included
**Devpost:** https://slackhack.devpost.com/

## Project: SlackOps Agent

**One-line pitch:** AI-powered DevOps incident response for Slack -- Claude analyzes alerts, creates tickets, notifies on-call via MCP tools.

**Problem:** When an incident fires, engineers waste 10-20 min manually: creating tickets, paging on-call, checking related PRs, updating status pages.
SlackOps Agent does it all in under 60 seconds from a single Slack message.

**Track:** "Slack Agent for Organizations" -- enterprise DevOps automation

**Why we win:**
- MCP server integration (required technology, our strongest skill)
- Claude AI for intelligent triage (not just keyword matching)
- Real business value: every engineering team has this pain
- Demo-able in 5 minutes with clear before/after

## Architecture

```
Slack Event (alert/mention in #incidents)
    -> Slack Bolt app (Python)
    -> Claude API (claude-sonnet-4-6) analyzes message
    -> MCP tool selection:
        * github_mcp: search related PRs/issues
        * jira_mcp: create incident ticket
        * pagerduty_mcp: page on-call engineer
        * status_mcp: update status page
    -> Response posted back to Slack thread
```

## MCP Tools to build

1. `github_mcp.py` -- search issues, list recent PRs by service
2. `jira_mcp.py` -- create/update issues (uses Jira Cloud API)
3. `status_mcp.py` -- post status update (Statuspage.io or mock)

Note: can mock Jira/GitHub for demo -- focus on the Claude + MCP orchestration

## Technical requirements (from rules)

- Slack Developer Program account: join at https://api.slack.com/developer-program (free)
- Slack developer sandbox: granted on joining developer program
- MCP server integration: check (our MCP servers)
- Slack AI capabilities: use Slack AI summarization in the agent response
- Demo video: 5 min showing end-to-end incident handling
- Architecture diagram: Claude -> Slack Bolt -> MCP tools

## Blockers (need Zac)

1. Join Slack Developer Program at https://api.slack.com/developer-program (free, instant)
2. Anthropic API key for Claude API calls
3. Devpost account registration (check if existing account works)

## Timeline

- Jun 23-25: Scaffold Slack Bolt app + mock MCP tools
- Jun 26-Jul 3: Build Claude integration + real demo scenario  
- Jul 4-10: Polish UI, demo recording, architecture diagram
- Jul 11-13: Devpost submission

## Demo scenario

1. Slack: `@SlackOps alert: API gateway latency spike to 8s (p99) in production`
2. Agent: "Analyzing... found 3 related issues, creating Jira ticket, paging @on-call-engineer"
3. Response in thread:
   - Jira ticket: INC-1234 (link)
   - Related PR: #4521 "Add rate limiting" (merged 2h ago)
   - On-call paged: @alice
   - Status page: "Investigating API performance issues"
4. Follow-up: `@SlackOps resolve INC-1234 -- rolled back #4521, latency back to normal`
5. Agent: closes ticket, updates status page, posts resolution summary
