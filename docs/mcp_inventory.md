# MCP Inventory

This document lists available MCP (Model Context Protocol) tools and their purposes in the Ozon automation project.

## Available MCP Tools

### DuckDuckGo MCP (DDG)
- **Purpose**: Web search and content fetching
- **Usage**: 
  - Search for official documentation URLs
  - Fetch and parse documentation content
  - Research API endpoints and integration details
- **Key Functions**:
  - `duckduckgo_search`: Search web with query
  - `duckduckgo_fetch_content`: Fetch and parse webpage URL

### Playwright MCP
- **Purpose**: Browser automation and UI testing
- **Usage**:
  - Test selectors on real web pages
  - Capture screenshots for documentation
  - Verify UI flows before implementation
- **Key Functions**:
  - Navigate to URLs
  - Take snapshots/accessibility trees
  - Interact with elements (click, type, etc.)
  - Capture console messages

## When to Use MCP Tools

### DDG MCP - Required for:
1. New API integrations (Ozon Seller API, OpenRouter API)
2. Finding official documentation URLs
3. Researching endpoint specifications
4. Understanding rate limits and error codes

### Playwright MCP - Required for:
1. All UI selector changes (Ozon, MPSTATS)
2. Verifying selectors work on real pages
3. Testing page navigation flows
4. Capturing reference screenshots

## Workflow

For any new integration or UI change:
1. Use DDG MCP to find official docs
2. Save documentation URL and findings in `docs/`
3. Use Playwright MCP to test on real page
4. Document selectors in `docs/selectors_*.md`
5. Implement code based on verified documentation
