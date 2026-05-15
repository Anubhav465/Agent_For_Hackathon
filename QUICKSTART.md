# AIRA Quick Start Guide

Get started with AIRA Diagnosis Agent in 5 minutes!

## 🚀 Quick Setup

### 1. Navigate to the AIRA directory
```bash
cd AIRA
```

### 2. Run the example (no setup required!)
```bash
python example_usage.py
```

The example uses mock implementations, so no API keys are needed for testing.

## 📝 Basic Usage

```python
from agents.agent_3_diagnosis import DiagnosisAgent
from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.stack_parser import StackTraceParser

# Initialize
github_client = GitHubClient()
llm_client = LLMClient()
stack_parser = StackTraceParser()

agent = DiagnosisAgent(
    github_client=github_client,
    llm_client=llm_client,
    stack_parser=stack_parser,
)

# Analyze an error
triage_output = {
    "error_message": "AttributeError: 'NoneType' object has no attribute 'id'",
    "stack_trace": "...",
    "severity": "P1",
    "service_name": "user-service",
    "confidence_score": 0.92,
}

result = agent.run(triage_output)
print(result)
```

## 🔑 Production Setup (Optional)

For production use with real APIs:

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set up environment variables
```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Configure your keys
```bash
export GITHUB_TOKEN="your_token"
export OPENAI_API_KEY="your_key"
```

## 📊 What You Get

The agent returns:
- **Root cause summary** - Clear explanation of the problem
- **Affected files** - List of files involved
- **Suggested fix type** - Type of fix needed
- **Confidence score** - How confident the diagnosis is (0.0-1.0)
- **Code snippets** - Relevant code examples

## 🎯 Key Features

✅ **Works out of the box** - Mock implementations for testing  
✅ **Multi-language support** - Python, Java, JavaScript, Go  
✅ **Smart filtering** - Ignores framework code  
✅ **Progressive expansion** - Starts minimal, expands if needed  
✅ **Token optimized** - Efficient LLM usage  
✅ **Production ready** - Full error handling and logging  

## 📚 Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check out [example_usage.py](example_usage.py) for more examples
- Explore the code in `agents/agent_3_diagnosis.py`

## 🆘 Troubleshooting

**Unicode errors on Windows?**
The example script automatically handles this. If you still see issues, run:
```bash
chcp 65001
python example_usage.py
```

**Import errors?**
Make sure you're in the AIRA directory:
```bash
cd AIRA
python example_usage.py
```

## 💡 Tips

1. Start with the mock implementations to understand the flow
2. The agent logs detailed information - check the console output
3. Confidence scores help you understand diagnosis quality
4. Progressive expansion happens automatically when needed

---

**Ready to dive deeper?** Check out the [README.md](README.md) for complete documentation!