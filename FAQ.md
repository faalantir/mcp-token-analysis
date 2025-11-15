# Frequently Asked Questions

## General Questions

### Q: Is this using real MCP servers?
**A:** No. We simulated MCP servers with realistic tool schemas. The token counting is real, but no actual API calls are made.

### Q: Why simulate instead of using real servers?
**A:** To make this reproducible. Anyone can run our code without:
- Setting up OAuth credentials
- Paying for API access
- Dealing with rate limits
- Handling real sensitive data

The token consumption patterns would be identical with real servers.

---

## Methodology Questions

### Q: How did you simulate "on-demand" tool loading?

**A:** Great question! Here's exactly what we modeled:

**Traditional Approach (what we measured):**
```python
system_prompt = """
Tool 1: gdrive_list_files [~130 tokens]
Tool 2: gdrive_get_document [~150 tokens]
Tool 3: gdrive_upload_file [~140 tokens]
Tool 4: salesforce_query [~120 tokens]
Tool 5: salesforce_update_record [~157 tokens]
Tool 6: salesforce_create_record [~135 tokens]
Tool 7: slack_send_message [~120 tokens]
Tool 8: slack_get_channel_history [~140 tokens]
"""
# Total: 1,043 tokens
```

**Code Execution Approach (what we measured):**
```python
# Step 1: Initial context (103 tokens)
system_prompt = """
Available servers:
- google-drive/ (3 tools)
- salesforce/ (3 tools)  
- slack/ (2 tools)
"""

# Step 2: AI explores based on task (307 tokens)
model_exploration = """
Read ./servers/google-drive/get_document.ts
[150 tokens - only this tool's definition]

Read ./servers/salesforce/update_record.ts
[157 tokens - only this tool's definition]
"""

# Total: 103 + 307 = 410 tokens for tool definitions
# vs 1,043 tokens in traditional approach
# = 60% reduction on tool definitions alone
```

**The "On-Demand" Part:**
- Traditional: AI gets 8 tools immediately
- Code Execution: AI gets a filesystem, then reads only 2 tools it needs
- We counted tokens for both the initial filesystem AND the exploration

### Q: But doesn't filesystem exploration cost tokens too?

**A:** Yes! We accounted for it:

| Component | Traditional | Code Execution |
|-----------|-------------|----------------|
| Tool definitions | 1,043 tokens (all 8) | 410 tokens (filesystem + 2 tools) |
| User request | 32 tokens | 32 tokens |
| Tool results | 8,587 tokens | 9 tokens |
| **Total** | **9,759 tokens** | **550 tokens** |

The savings come from TWO places:
1. **Selective tool loading** (60% savings on definitions)
2. **Data staying in execution environment** (99% savings on results)

### Q: What if the AI needs to explore multiple times?

**A:** Good edge case! In our scenario:
- AI explores once, finds 2 tools, writes code
- If it needed trial-and-error, it would cost more tokens

**However:** Even if AI explored ALL 8 tools individually:
- Traditional: 1,043 tokens upfront
- Code execution: 103 + (8 × ~150) = ~1,303 tokens

The real savings come from avoiding data duplication (the 8,587 vs 9 token difference).

---

## Token Counting Questions

### Q: How do you count tokens?

**A:** We use `tiktoken` with the `cl100k_base` encoding:
```python
import tiktoken
encoding = tiktoken.get_encoding("cl100k_base")
token_count = len(encoding.encode(text))
```

This is the same tokenizer used by:
- GPT-4, GPT-4 Turbo
- Claude (uses a similar tokenizer)

You can verify our counts by running the code yourself.

### Q: Did you count tokens for the code the AI generates?

**A:** Yes! In the code execution approach:
```python
model_response = """
```typescript
const doc = await gdrive.getDocument({ documentId: 'abc123' });
await salesforce.updateRecord({
  objectType: 'Lead',
  recordId: '00Q5f000001abcXYZ',
  data: { Notes: doc.content }
});
```
"""
# This costs 99 tokens
```

We counted every token in both approaches.

---

## Results Questions

### Q: Why is your result 94.4% vs the blog's 98.7%?

**A:** Different scenarios:

**Our test:**
- 8 tools available, 2 needed
- ~4,250 token document

**Blog's likely scenario:**
- 100+ tools available, 2 needed
- Similar document size

With more available tools, the savings increase because:
- Traditional: 100 tools × 150 tokens = 15,000 tokens just for definitions
- Code execution: Still only loads 2 tools = ~400 tokens

**We could achieve 98.7%** by simulating 100 tools instead of 8.

### Q: What about the cost of running code execution environments?

**A:** Excellent point! We explicitly note this in the limitations:

```
What We Did NOT Test:
- ❌ Actual code execution environment overhead
```

Real-world considerations:
- **Infrastructure cost** of running code execution (Docker, sandboxing)
- **Latency** of spinning up execution environments
- **Security** overhead for code validation

Our analysis shows **token/API cost savings**. Organizations need to weigh this against infrastructure costs.

### Q: Does this work for all types of tasks?

**A:** No! Savings depend on:

**High savings scenarios:**
- Many tools available, few needed
- Large data transfers between tools
- Multi-step workflows

**Low savings scenarios:**
- Simple single-tool tasks
- Small data payloads
- Need most/all available tools

We tested a favorable scenario. Your mileage may vary.

---

## Implementation Questions

### Q: How would this actually work in production?

**A:** The code execution approach requires:

1. **MCP Client** that generates filesystem-like structure from tool definitions
2. **Code Execution Environment** (sandboxed, e.g., Docker, E2B, Firecracker)
3. **Tool Wrapper Library** that maps filesystem paths to actual MCP tool calls
4. **Agent that can write code** (Claude, GPT-4, etc.)

Example architecture:
```
User Request
    ↓
Agent (Claude/GPT-4)
    ↓
Generates TypeScript/Python code
    ↓
Execution Environment
    ↓
callMCPTool() wrapper functions
    ↓
Actual MCP Servers (Google Drive, Salesforce, etc.)
    ↓
Results (stay in execution env)
    ↓
Summary back to Agent
```

### Q: Can I use this with existing MCP servers?

**A:** Yes! You'd need to:
1. Connect to your MCP servers
2. Generate a filesystem structure from their tool definitions
3. Provide a runtime that maps file paths to MCP tool calls
4. Use an LLM with code execution capabilities

This is what Anthropic's blog post describes. We just validated the token savings.

---

## Reproducibility Questions

### Q: Can I modify the scenario?

**A:** Absolutely! The code is designed to be modified:

```python
# Change document size
MEETING_TRANSCRIPT = "..." * 20  # Make it 2x bigger

# Add more tools
TOOL_DEFINITIONS["new_tool"] = """..."""

# Change pricing
INPUT_COST_PER_MTOK = 3.00  # Use Claude pricing instead
```

Run it again and see how results change.

### Q: How do I verify your token counts?

**A:** Run the code:
```bash
python quick_test.py
```

It will show detailed token breakdown:
```
Traditional Approach:
  system_prompt: 1,043 tokens
  tool_result_1: 4,281 tokens
  ...
```

You can also manually count with tiktoken:
```python
import tiktoken
enc = tiktoken.get_encoding("cl100k_base")
print(len(enc.encode("your text here")))
```

---

## Limitations

### Q: What are the biggest limitations of this analysis?

**A:** Transparency is key. Here are the main ones:

1. **Simulation vs Reality:** No real MCP servers, no real code execution
2. **Favorable Scenario:** We tested 2 out of 8 tools. If you need 7 out of 8, savings are minimal.
3. **No Infrastructure Costs:** We only measured token/API costs, not Docker/sandbox costs
4. **Single Scenario:** Real-world usage would need multiple scenario tests
5. **Tool Schema Accuracy:** Our schemas are realistic but not from production servers

### Q: What would make this analysis more rigorous?

**A:** Great question! To improve:

1. **Use real MCP servers** from https://github.com/modelcontextprotocol/servers
2. **Test multiple scenarios:**
   - Best case: 2/100 tools needed
   - Average case: 10/50 tools needed
   - Worst case: 40/50 tools needed
3. **Measure actual code execution overhead** (E2B, Docker, etc.)
4. **Test with different document sizes** (1KB, 10KB, 100KB, 1MB)
5. **Include error cases** (What if code fails? Retry costs?)

We focused on validating the core claim in one realistic scenario. Full production analysis would be broader.

---

## Questions About This Analysis

### Q: Who created this?

**A:** This analysis was created to independently validate Anthropic's blog post claims. All code and methodology are open source.

### Q: Can I use this in my own writing?

**A:** Yes! MIT License. Please cite:
```
MCP Token Analysis: Validating Code Execution Efficiency
[Your GitHub link]
```

### Q: I found an issue/have a suggestion

**A:** Please open an issue on GitHub or submit a PR. The goal is transparent, rigorous analysis.

---

## Still Have Questions?

Open an issue on GitHub or contact via LinkedIn. Constructive criticism and challenges to our methodology are welcome!
