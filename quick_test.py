#!/usr/bin/env python3
"""
Quick test to validate MCP token reduction claims
Single scenario: Read Google Doc and update Salesforce record
"""

import tiktoken
from typing import Dict, Any

# Initialize tokenizer (same as GPT-4 and Claude use)
encoding = tiktoken.get_encoding("cl100k_base")

# GPT-4 Turbo pricing (Nov 2024)
INPUT_COST_PER_MTOK = 10.00   # $10 per million input tokens
OUTPUT_COST_PER_MTOK = 30.00  # $30 per million output tokens

def count_tokens(text: str) -> int:
    """Count tokens in a string"""
    return len(encoding.encode(text))

def calculate_cost(input_tokens: int, output_tokens: int) -> float:
    """Calculate cost in USD"""
    input_cost = (input_tokens / 1_000_000) * INPUT_COST_PER_MTOK
    output_cost = (output_tokens / 1_000_000) * OUTPUT_COST_PER_MTOK
    return input_cost + output_cost

# Realistic MCP tool definitions (based on actual MCP schemas)
TOOL_DEFINITIONS = {
    "gdrive_list_files": """
{
  "name": "gdrive_list_files",
  "description": "List files in Google Drive with optional filtering by name, type, or parent folder",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "Search query to filter files"},
      "pageSize": {"type": "integer", "description": "Number of files to return (max 100)"},
      "pageToken": {"type": "string", "description": "Token for pagination"}
    }
  }
}
""",
    "gdrive_get_document": """
{
  "name": "gdrive_get_document",
  "description": "Retrieves the full content of a Google Doc by its document ID, including text, formatting, and metadata",
  "inputSchema": {
    "type": "object",
    "properties": {
      "documentId": {"type": "string", "description": "The unique ID of the Google Doc", "required": true},
      "fields": {"type": "string", "description": "Specific fields to return (e.g., 'body,title')"}
    },
    "required": ["documentId"]
  }
}
""",
    "gdrive_upload_file": """
{
  "name": "gdrive_upload_file",
  "description": "Upload a new file to Google Drive",
  "inputSchema": {
    "type": "object",
    "properties": {
      "name": {"type": "string", "description": "Name of the file", "required": true},
      "mimeType": {"type": "string", "description": "MIME type of the file"},
      "content": {"type": "string", "description": "Base64 encoded file content", "required": true},
      "parentId": {"type": "string", "description": "Parent folder ID"}
    },
    "required": ["name", "content"]
  }
}
""",
    "salesforce_query": """
{
  "name": "salesforce_query",
  "description": "Execute a SOQL query to retrieve Salesforce records",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "SOQL query string", "required": true},
      "limit": {"type": "integer", "description": "Maximum number of records to return"}
    },
    "required": ["query"]
  }
}
""",
    "salesforce_update_record": """
{
  "name": "salesforce_update_record",
  "description": "Update an existing Salesforce record with new field values",
  "inputSchema": {
    "type": "object",
    "properties": {
      "objectType": {"type": "string", "description": "Salesforce object type (Lead, Contact, Account, etc.)", "required": true},
      "recordId": {"type": "string", "description": "The unique ID of the record to update", "required": true},
      "data": {"type": "object", "description": "Fields to update with their new values", "required": true}
    },
    "required": ["objectType", "recordId", "data"]
  }
}
""",
    "salesforce_create_record": """
{
  "name": "salesforce_create_record",
  "description": "Create a new Salesforce record",
  "inputSchema": {
    "type": "object",
    "properties": {
      "objectType": {"type": "string", "description": "Salesforce object type", "required": true},
      "data": {"type": "object", "description": "Field values for the new record", "required": true}
    },
    "required": ["objectType", "data"]
  }
}
""",
    "slack_send_message": """
{
  "name": "slack_send_message",
  "description": "Send a message to a Slack channel",
  "inputSchema": {
    "type": "object",
    "properties": {
      "channel": {"type": "string", "description": "Channel ID or name", "required": true},
      "text": {"type": "string", "description": "Message text", "required": true},
      "thread_ts": {"type": "string", "description": "Thread timestamp for replies"}
    },
    "required": ["channel", "text"]
  }
}
""",
    "slack_get_channel_history": """
{
  "name": "slack_get_channel_history",
  "description": "Retrieve message history from a Slack channel",
  "inputSchema": {
    "type": "object",
    "properties": {
      "channel": {"type": "string", "description": "Channel ID", "required": true},
      "limit": {"type": "integer", "description": "Number of messages to retrieve"},
      "oldest": {"type": "string", "description": "Oldest timestamp to include"}
    },
    "required": ["channel"]
  }
}
"""
}

# Simulated document content (realistic size for a meeting transcript)
MEETING_TRANSCRIPT = """Meeting Transcript - Q4 Sales Review
Date: November 10, 2024
Attendees: Sarah Chen (Sales Director), Mike Johnson (VP Sales), Team

[00:00] Sarah: Good morning everyone. Let's dive into our Q4 performance...
[00:15] Mike: Thanks Sarah. I want to start by highlighting our key wins this quarter...
[01:30] Sarah: Our enterprise segment grew 45% year-over-year, which exceeded our projections...
[03:45] Mike: The SMB segment saw some challenges, particularly in the retail vertical...
[05:20] Sarah: Let's discuss our pipeline for Q1. We have several large deals in progress...
[08:00] Mike: I'm particularly excited about the финтеch partnerships we're developing...
[10:30] Sarah: Our win rate improved from 23% to 31% this quarter...
[12:45] Mike: The new sales enablement tools have made a significant impact...
[15:00] Sarah: Let's review individual territory performance...
[18:30] Mike: East coast territories are performing exceptionally well...
[22:00] Sarah: We need to focus on the competitive landscape in Q1...
[25:45] Mike: Let me summarize our action items and next steps...
[28:00] Sarah: Great discussion team. Let's reconvene next week.

Key Takeaways:
- Q4 revenue: $4.2M (38% growth)
- Enterprise segment leading growth
- Pipeline value for Q1: $12.5M
- Win rate improvement: 23% → 31%
- Focus areas: SMB retail vertical, competitive positioning
- Next meeting: November 17, 2024

Action Items:
1. Update sales training materials (Mike) - Due Nov 15
2. Competitive analysis report (Sarah) - Due Nov 20
3. Q1 territory planning (All) - Due Nov 22
4. Review pricing strategy (Mike) - Due Dec 1
""" * 10  # Multiply to simulate longer transcript (~5000 tokens)

def simulate_traditional_approach() -> Dict[str, Any]:
    """Simulate traditional MCP approach: load all tools upfront"""
    
    # Step 1: System prompt with ALL tool definitions
    all_tools_text = "\n\n".join([f"Tool {i+1}:\n{tool}" 
                                   for i, tool in enumerate(TOOL_DEFINITIONS.values())])
    
    system_prompt = f"""You are an AI assistant with access to the following MCP tools:

{all_tools_text}

Use these tools to complete user requests."""
    
    # Step 2: User request
    user_request = 'Read the meeting transcript from Google Doc "abc123" and add it to Salesforce lead "00Q5f000001abcXYZ" in the Notes field.'
    
    # Step 3: Model response (tool call)
    model_response_1 = """I'll help you with that. Let me first retrieve the document from Google Drive.

Tool call: gdrive_get_document({"documentId": "abc123"})"""
    
    # Step 4: Tool result comes back through context
    tool_result_1 = f"""Tool result:
{{
  "documentId": "abc123",
  "title": "Q4 Sales Review Meeting",
  "content": "{MEETING_TRANSCRIPT}"
}}"""
    
    # Step 5: Model makes second tool call, embedding the full transcript
    model_response_2 = f"""Now I'll update the Salesforce record with the transcript.

Tool call: salesforce_update_record({{
  "objectType": "Lead",
  "recordId": "00Q5f000001abcXYZ",
  "data": {{
    "Notes": "{MEETING_TRANSCRIPT}"
  }}
}})"""
    
    # Step 6: Final tool result
    tool_result_2 = """Tool result:
{
  "success": true,
  "recordId": "00Q5f000001abcXYZ",
  "updated": ["Notes"]
}"""
    
    # Count tokens at each step
    tokens = {
        "system_prompt": count_tokens(system_prompt),
        "user_request": count_tokens(user_request),
        "model_response_1": count_tokens(model_response_1),
        "tool_result_1": count_tokens(tool_result_1),
        "model_response_2": count_tokens(model_response_2),
        "tool_result_2": count_tokens(tool_result_2)
    }
    
    # Total input tokens (everything that goes into model context)
    total_input = (tokens["system_prompt"] + tokens["user_request"] + 
                   tokens["tool_result_1"] + tokens["model_response_1"] +
                   tokens["tool_result_2"])
    
    # Total output tokens (model generates responses)
    total_output = tokens["model_response_1"] + tokens["model_response_2"]
    
    return {
        "approach": "Traditional (Direct Tool Calls)",
        "input_tokens": total_input,
        "output_tokens": total_output,
        "total_tokens": total_input + total_output,
        "cost": calculate_cost(total_input, total_output),
        "details": tokens
    }

def simulate_code_execution_approach() -> Dict[str, Any]:
    """Simulate code execution approach: load tools on-demand"""
    
    # Step 1: System prompt with filesystem structure (not full definitions)
    system_prompt = """You are an AI assistant with code execution capabilities.

Available MCP servers in ./servers/:
- google-drive/ (3 tools: list_files, get_document, upload_file)
- salesforce/ (3 tools: query, update_record, create_record)
- slack/ (2 tools: send_message, get_channel_history)

You can explore tool definitions by reading files like:
- ./servers/google-drive/get_document.ts
- ./servers/salesforce/update_record.ts

Write code to complete tasks using these tools."""
    
    # Step 2: User request (same as before)
    user_request = 'Read the meeting transcript from Google Doc "abc123" and add it to Salesforce lead "00Q5f000001abcXYZ" in the Notes field.'
    
    # Step 3: Model explores filesystem and reads only needed tools
    model_exploration = """Let me check the tool definitions I need:

Read ./servers/google-drive/get_document.ts:
""" + TOOL_DEFINITIONS["gdrive_get_document"] + """

Read ./servers/salesforce/update_record.ts:
""" + TOOL_DEFINITIONS["salesforce_update_record"]
    
    # Step 4: Model writes code (data stays in execution environment)
    model_response = """Now I'll write code to complete the task:

```typescript
import * as gdrive from './servers/google-drive';
import * as salesforce from './servers/salesforce';

const doc = await gdrive.getDocument({ documentId: 'abc123' });
await salesforce.updateRecord({
  objectType: 'Lead',
  recordId: '00Q5f000001abcXYZ',
  data: { Notes: doc.content }
});

console.log('Successfully updated lead with meeting transcript');
```"""
    
    # Step 5: Execution result (only summary comes back, not full transcript)
    execution_result = """Execution output:
Successfully updated lead with meeting transcript"""
    
    # Count tokens
    tokens = {
        "system_prompt": count_tokens(system_prompt),
        "user_request": count_tokens(user_request),
        "model_exploration": count_tokens(model_exploration),
        "model_response": count_tokens(model_response),
        "execution_result": count_tokens(execution_result)
    }
    
    # Total input tokens (filesystem + request + execution result)
    total_input = (tokens["system_prompt"] + tokens["user_request"] + 
                   tokens["execution_result"])
    
    # Total output tokens (exploration + code generation)
    total_output = tokens["model_exploration"] + tokens["model_response"]
    
    return {
        "approach": "Code Execution (MCP as APIs)",
        "input_tokens": total_input,
        "output_tokens": total_output,
        "total_tokens": total_input + total_output,
        "cost": calculate_cost(total_input, total_output),
        "details": tokens
    }

def print_comparison(traditional: Dict, code_exec: Dict):
    """Print side-by-side comparison in tabular format"""
    
    print("\n" + "="*80)
    print("MCP TOKEN CONSUMPTION COMPARISON")
    print("="*80)
    print("\nScenario: Read Google Doc and update Salesforce record")
    print("Tools available: 8 tools across 3 MCP servers")
    print("Tools needed: 2 (gdrive_get_document, salesforce_update_record)")
    print(f"Document size: ~{count_tokens(MEETING_TRANSCRIPT):,} tokens")
    print("\n" + "-"*80)
    
    # Main comparison table
    print(f"\n{'Metric':<30} {'Traditional':<20} {'Code Execution':<20} {'Difference':<10}")
    print("-"*80)
    
    print(f"{'Input Tokens':<30} {traditional['input_tokens']:>18,}  {code_exec['input_tokens']:>18,}  {traditional['input_tokens'] - code_exec['input_tokens']:>8,}")
    print(f"{'Output Tokens':<30} {traditional['output_tokens']:>18,}  {code_exec['output_tokens']:>18,}  {traditional['output_tokens'] - code_exec['output_tokens']:>8,}")
    print(f"{'Total Tokens':<30} {traditional['total_tokens']:>18,}  {code_exec['total_tokens']:>18,}  {traditional['total_tokens'] - code_exec['total_tokens']:>8,}")
    
    print("-"*80)
    
    print(f"{'Cost per Request':<30} ${traditional['cost']:>17.4f}  ${code_exec['cost']:>17.4f}  ${traditional['cost'] - code_exec['cost']:>7.4f}")
    
    # Calculate reduction percentage
    token_reduction = ((traditional['total_tokens'] - code_exec['total_tokens']) / traditional['total_tokens']) * 100
    cost_reduction = ((traditional['cost'] - code_exec['cost']) / traditional['cost']) * 100
    
    print("\n" + "="*80)
    print(f"TOKEN REDUCTION: {token_reduction:.1f}%")
    print(f"COST REDUCTION:  {cost_reduction:.1f}%")
    print("="*80)
    
    # Extrapolated savings
    print("\nEXTRAPOLATED MONTHLY SAVINGS (GPT-4 Turbo Pricing):")
    print("-"*80)
    
    volumes = [100, 1000, 10000, 100000]
    print(f"{'Monthly Requests':<20} {'Traditional':<15} {'Code Execution':<15} {'Savings':<15}")
    print("-"*80)
    
    for volume in volumes:
        trad_cost = traditional['cost'] * volume
        code_cost = code_exec['cost'] * volume
        savings = trad_cost - code_cost
        print(f"{volume:>18,}  ${trad_cost:>13.2f}  ${code_cost:>13.2f}  ${savings:>13.2f}")
    
    print("\n" + "="*80)
    
    # Detailed breakdown
    print("\nDETAILED TOKEN BREAKDOWN:")
    print("-"*80)
    print("\nTraditional Approach:")
    for key, value in traditional['details'].items():
        print(f"  {key:<25} {value:>8,} tokens")
    
    print("\nCode Execution Approach:")
    for key, value in code_exec['details'].items():
        print(f"  {key:<25} {value:>8,} tokens")
    
    print("\n" + "="*80)
    print("\nKEY INSIGHT:")
    print("The transcript (~5,000 tokens) flows through the traditional approach TWICE:")
    print("  1. In the tool result after reading from Google Drive")
    print("  2. Embedded in the model's next tool call to Salesforce")
    print("\nWith code execution, the transcript stays in the execution environment")
    print("and never enters the model's context window.")
    print("="*80 + "\n")

def main():
    print("\nRunning MCP Token Analysis - Quick Test")
    print("This will take about 5 seconds...\n")
    
    # Run both approaches
    traditional = simulate_traditional_approach()
    code_exec = simulate_code_execution_approach()
    
    # Print comparison
    print_comparison(traditional, code_exec)
    
    # Save results to file
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quick_test_results.txt')
    with open(output_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("MCP TOKEN CONSUMPTION COMPARISON - QUICK TEST RESULTS\n")
        f.write("="*80 + "\n\n")
        f.write(f"Traditional Approach:\n")
        f.write(f"  Total Tokens: {traditional['total_tokens']:,}\n")
        f.write(f"  Cost: ${traditional['cost']:.4f}\n\n")
        f.write(f"Code Execution Approach:\n")
        f.write(f"  Total Tokens: {code_exec['total_tokens']:,}\n")
        f.write(f"  Cost: ${code_exec['cost']:.4f}\n\n")
        
        token_reduction = ((traditional['total_tokens'] - code_exec['total_tokens']) / traditional['total_tokens']) * 100
        f.write(f"Reduction: {token_reduction:.1f}%\n")
        f.write(f"Savings: ${traditional['cost'] - code_exec['cost']:.4f} per request\n")
    
    print("✅ Results saved to: quick_test_results.txt\n")

if __name__ == "__main__":
    main()
