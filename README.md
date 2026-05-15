# AIRA - AI-Powered Debugging System

**AIRA** (Autonomous Intelligent Root-cause Analyzer) is a production-grade multi-agent AI debugging system that automatically analyzes errors, diagnoses root causes, generates fixes, and creates Pull Requests.

## 🎯 Overview

AIRA consists of four specialized agents working together:

1. **Agent 1 (Ingestion)** - Collects logs and error reports
2. **Agent 2 (Triage)** - Extracts structured error information
3. **Agent 3 (Diagnosis)** - Analyzes stack traces and determines root cause ⭐ **[Implemented]**
4. **Agent 4 (Fix)** - Generates code patches and creates PRs ⭐ **[Implemented]**

This repository contains complete implementations of **Agent 3 (Diagnosis Agent)** and **Agent 4 (Fix Agent)** with all supporting utilities.

## 📁 Project Structure

```
AIRA/
├── agents/
│   ├── __init__.py
│   ├── agent_3_diagnosis.py      # Diagnosis agent
│   └── agent_4_fix.py            # Fix agent
├── utils/
│   ├── __init__.py
│   ├── github_client.py          # GitHub API client
│   ├── llm_client.py             # LLM integration
│   ├── stack_parser.py           # Stack trace parser
│   ├── patch_generator.py        # Patch utilities
│   └── slack_client.py           # Slack integration
├── models/
│   ├── __init__.py
│   └── state_schema.py           # Data models
├── example_usage.py              # Agent 3 examples
├── example_agent_4.py            # Agent 4 examples
└── README.md                     # This file
```

## 🚀 Features

### Agent 3 (Diagnosis Agent)

- ✅ **Multi-language stack trace parsing** (Python, Java, JavaScript, Go)
- ✅ **Intelligent frame filtering** (excludes framework/library code)
- ✅ **Progressive context expansion** (starts minimal, expands if needed)
- ✅ **LLM-based root cause analysis** (supports OpenAI, Anthropic)
- ✅ **Token-optimized** (max 2000 tokens per analysis)
- ✅ **Code context caching** (5-minute TTL)
- ✅ **Confidence scoring** (0.0 to 1.0)
- ✅ **Fallback diagnosis** (works without stack traces)
- ✅ **Production-ready** (full error handling, logging)

### Agent 4 (Fix Agent)

- ✅ **Automatic fix generation** (LLM-powered code patches)
- ✅ **Intelligent decision routing** (auto-fix vs escalation)
- ✅ **Safety checks** (confidence, severity, file patterns)
- ✅ **Patch validation** (syntax checking, size limits)
- ✅ **Test generation** (automatic regression tests)
- ✅ **GitHub PR creation** (automated pull requests)
- ✅ **Slack escalation** (human review for unsafe changes)
- ✅ **Unsafe file detection** (auth, config, migrations, etc.)

## 📋 Requirements

- Python 3.11+
- No external dependencies for core functionality
- Optional: OpenAI API key or Anthropic API key for production use


## 🔄 Complete Workflow

```
Error Occurs → Agent 1 (Ingestion) → Agent 2 (Triage) → Agent 3 (Diagnosis) → Agent 4 (Fix)
                                                              ↓                      ↓
                                                      Root Cause Analysis    Auto-Fix or Escalate
                                                              ↓                      ↓
                                                      Confidence Score        GitHub PR or Slack
```

### Decision Flow (Agent 4)

Agent 4 automatically decides whether to create a PR or escalate based on:

| Criteria | Auto-Fix | Escalate |
|----------|----------|----------|
| Confidence | ≥ 0.85 | < 0.85 |
| Severity | P1, P2, P3 | P0 |
| File Count | ≤ 3 files | > 3 files |
| File Safety | Safe files | Auth, config, migrations |
| Validation | Passes | Fails |

## 🔧 Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd AIRA
```

2. Set up environment variables (optional for production):
```bash
export GITHUB_TOKEN="your_github_token"
export GITHUB_REPO_OWNER="your_org"
export GITHUB_REPO_NAME="your_repo"
export OPENAI_API_KEY="your_openai_key"
# OR
export ANTHROPIC_API_KEY="your_anthropic_key"
```

## 💻 Usage

### Basic Usage

```python
from agents.agent_3_diagnosis import DiagnosisAgent
from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.stack_parser import StackTraceParser

# Initialize clients
github_client = GitHubClient(
    repo_owner="example-org",
    repo_name="example-repo",
)
llm_client = LLMClient(provider="openai", model="gpt-4")
stack_parser = StackTraceParser()

# Initialize agent
agent = DiagnosisAgent(
    github_client=github_client,
    llm_client=llm_client,
    stack_parser=stack_parser,
)

# Prepare triage output (from Agent 2)
triage_output = {
    "error_message": "AttributeError: 'NoneType' object has no attribute 'id'",
    "stack_trace": """Traceback (most recent call last):
  File "app/services/user_service.py", line 42, in get_user_name
    return f"{user['first_name']} {user['last_name']}"
AttributeError: 'NoneType' object has no attribute 'id'""",
    "severity": "P1",
    "service_name": "user-service",
    "confidence_score": 0.92,
}

# Run diagnosis
result = agent.run(triage_output)

# Access results
print(f"Root Cause: {result['root_cause_summary']}")
print(f"Affected Files: {result['affected_files']}")
print(f"Suggested Fix: {result['suggested_fix_type']}")
print(f"Confidence: {result['confidence_score']:.2%}")

### Agent 4 Usage (Fix Agent)

```python
from agents.agent_4_fix import FixAgent
from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.patch_generator import PatchGenerator
from utils.slack_client import SlackClient

# Initialize clients
github_client = GitHubClient(repo_owner="org", repo_name="repo")
llm_client = LLMClient(provider="openai", model="gpt-4")
patch_generator = PatchGenerator()
slack_client = SlackClient()

# Initialize fix agent
fix_agent = FixAgent(
    github_client=github_client,
    llm_client=llm_client,
    patch_generator=patch_generator,
    slack_client=slack_client,
    auto_fix_threshold=0.85,
    max_files=3,
    max_changed_lines=500,
)

# Diagnosis output from Agent 3
diagnosis_output = {
    "root_cause_summary": "User object is None when accessing user.id",
    "affected_files": ["app/services/user_service.py"],
    "affected_functions": ["get_user_name"],
    "suggested_fix_type": "Add null check before accessing user.id",
    "fix_description": "Validate user is not None before dereferencing",
    "confidence_score": 0.93,
    "severity": "P1",
    "service_name": "user-service",
}

# Run fix agent
result = fix_agent.run(diagnosis_output)

# Check result
if result['action'] == 'auto_pr':
    print(f"PR Created: {result['pr_url']}")
    print(f"Branch: {result['branch_name']}")
    print(f"Tests: {result['tests_generated']}")
else:
    print(f"Escalated: {result['reason']}")
    print(f"Slack: {result['slack_message_ts']}")
```

### Complete Pipeline (Agent 3 → Agent 4)

```python
# Step 1: Diagnosis
diagnosis_result = diagnosis_agent.run(triage_output)

# Step 2: Fix (if diagnosis confidence is good)
if diagnosis_result['confidence_score'] >= 0.70:
    fix_result = fix_agent.run(diagnosis_result)
    
    if fix_result['action'] == 'auto_pr':
        print(f"✅ Auto-fix PR created: {fix_result['pr_url']}")

### Running Examples

**Agent 3 (Diagnosis) Examples:**
```bash
cd AIRA
python example_usage.py
```

**Agent 4 (Fix) Examples:**
```bash
cd AIRA
python example_agent_4.py
```
    else:
        print(f"⚠️  Escalated to Slack: {fix_result['reason']}")
```
```

### Running Examples

```bash
cd AIRA
python example_usage.py
```

This will run through 4 example scenarios demonstrating different error types.

## 📊 Input/Output Schema

### Input (from Agent 2 - Triage)

```python
{
    "error_message": str,        # The error message
    "stack_trace": str,          # Full stack trace
    "severity": str,             # P0, P1, P2, P3
    "service_name": str,         # Name of affected service
    "confidence_score": float,   # Triage confidence (0.0-1.0)
}
```

### Output (to Agent 4 - Fix)

```python
{
    "root_cause_summary": str,           # Root cause description
    "affected_files": List[str],         # List of affected files
    "suggested_fix_type": str,           # Type of fix needed
    "confidence_score": float,           # Diagnosis confidence (0.0-1.0)
    "context_code_snippets": List[str],  # Relevant code snippets
}
```

## 🎯 Diagnosis Strategy

The agent follows a sophisticated multi-step process:

### 1. Stack Trace Parsing
- Extracts file paths, line numbers, and function names
- Supports multiple programming languages

### 2. Frame Filtering
- Excludes framework/library code (site-packages, node_modules, etc.)
- Prioritizes application code
- Selects top 2 most relevant frames

### 3. Context Fetching
- Starts with minimal context (±2 lines)
- Fetches from GitHub with caching
- Removes comments and blank lines

### 4. LLM Analysis
- Sends structured prompt to LLM
- Requests JSON response with schema validation

### 5. Progressive Expansion
- If confidence < 0.85: expand to ±5 lines
- If still < 0.85: expand to ±10 lines (full function)
- Returns best result

### 6. Fallback Mode
- If no stack frames: diagnose from error message only
- Caps confidence at 0.7 for fallback

## 📈 Confidence Levels

| Score | Level | Description |
|-------|-------|-------------|
| ≥ 0.90 | 🟢 High | Very confident in diagnosis |
| 0.85-0.89 | 🟡 Good | Confident, minor uncertainty |
| 0.70-0.84 | 🟠 Moderate | Reasonable confidence |
| < 0.70 | 🔴 Low | Low confidence, needs review |

## 🔍 Suggested Fix Types

The agent can suggest various fix types:

- Add null check
- Correct import path
- Initialize variable before use
- Handle division by zero
- Update API contract
- Fix async await usage
- Add bounds check
- Correct SQL query
- Add error handling
- Validate input parameters

## ⚙️ Configuration

### DiagnosisAgent Parameters

```python
DiagnosisAgent(
    github_client: GitHubClient,      # Required
    llm_client: LLMClient,            # Required
    stack_parser: StackTraceParser,   # Required
    max_frames: int = 2,              # Max frames to analyze
    token_budget: int = 2000,         # Max tokens per LLM call
    cache_ttl_seconds: int = 300,     # Cache TTL (5 minutes)
)
```

### GitHubClient Parameters

```python
GitHubClient(
    token: str = None,                # GitHub token (or from env)
    repo_owner: str = None,           # Repo owner (or from env)
    repo_name: str = None,            # Repo name (or from env)
    branch: str = "main",             # Branch to fetch from
)
```

### LLMClient Parameters

```python
LLMClient(
    provider: str = "openai",         # "openai", "anthropic", "local"
    model: str = "gpt-4",             # Model name
    api_key: str = None,              # API key (or from env)
    temperature: float = 0.1,         # Sampling temperature
    max_tokens: int = 1000,           # Max response tokens
)
```

## 🧪 Testing

The implementation includes mock clients for testing without API keys:

```python
# Mock mode (no API keys needed)
github_client = GitHubClient()  # Uses mock data
llm_client = LLMClient()        # Uses mock responses
```

## 📝 Logging

The agent provides detailed logging:

```
INFO - Parsed 5 frames from stack trace
INFO - Selected 2 relevant frames
DEBUG - Cache hit for app/services/user_service.py:2:42
INFO - Attempt 1 (±2 lines): confidence=0.82
INFO - Expanding context to ±5 lines
INFO - Attempt 2 (±5 lines): confidence=0.91
INFO - Diagnosis completed in 1.23s with confidence 0.91
```

## 🚀 Production Deployment

### For Production Use:

1. **Set up real API keys**:
   ```bash
   export GITHUB_TOKEN="ghp_..."
   export OPENAI_API_KEY="sk-..."
   ```

2. **Install production dependencies**:
   ```bash
   pip install requests openai anthropic
   ```

3. **Update client implementations**:
   - Uncomment API calls in `github_client.py`
   - Uncomment API calls in `llm_client.py`

4. **Configure monitoring**:
   - Set up logging to your monitoring system
   - Track confidence scores and execution times
   - Monitor cache hit rates

5. **Optimize for scale**:
   - Use Redis for distributed caching
   - Implement rate limiting
   - Add retry logic with exponential backoff

## 🔒 Security Considerations

- Store API keys in environment variables or secrets manager
- Validate all input data
- Sanitize code snippets before sending to LLM
- Implement rate limiting
- Use least-privilege GitHub tokens
- Monitor for sensitive data in logs

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- [ ] Add support for more programming languages
- [ ] Implement async/await for parallel processing
- [ ] Add Redis caching support
- [ ] Create comprehensive test suite
- [ ] Add metrics and monitoring
- [ ] Implement Agent 1, 2, and 4
- [ ] Add web UI for visualization

## 📄 License

[Your License Here]

## 👥 Authors

[Your Name/Team]

## 🙏 Acknowledgments

Built as part of the AIRA multi-agent debugging system project.

---

**Note**: This implementation uses mock clients by default for demonstration. For production use, configure real API keys and uncomment the actual API calls in the client implementations.