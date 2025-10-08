# 🤖 Auto-Review-Bot

An intelligent, automated code review bot that analyzes GitHub Pull Requests and provides comprehensive feedback using AI and static analysis.

## 🎯 Features

- **🔍 Automated PR Detection**: Automatically triggers when PRs are opened or updated
- **🧠 AI-Powered Reviews**: Uses Claude AI to provide intelligent, contextual code feedback
- **🛡️ Security Analysis**: Detects potential security vulnerabilities (hardcoded secrets, unsafe functions)
- **📝 Static Analysis**: Runs linting tools (Flake8, Pylint) to catch code quality issues
- **✨ Code Quality Checks**: Identifies anti-patterns, long functions, and readability issues
- **📊 Graded Reviews**: Provides a numeric score (0-10) with detailed breakdown
- **💬 Natural Language Feedback**: AI-generated suggestions in clear, actionable language

## 🏗️ Architecture

```
┌─────────────┐
│   GitHub    │
│   Webhook   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│   FastAPI       │
│   Server        │
└────────┬────────┘
         │
         ├──────────┐
         ▼          ▼
┌────────────┐  ┌──────────────┐
│  GitHub    │  │   Review     │
│  Handler   │  │   Engine     │
└────────────┘  └──────┬───────┘
                       │
                ┌──────┴───────┐
                ▼              ▼
        ┌──────────────┐  ┌──────────┐
        │   Static     │  │  Claude  │
        │   Analyzer   │  │    AI    │
        └──────────────┘  └──────────┘
```

## 📦 Installation

### Prerequisites

- Python 3.9+
- GitHub Personal Access Token
- Anthropic API Key (for Claude)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd Auto-Review-Bot
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your credentials:
   ```env
   GITHUB_TOKEN=ghp_your_github_token_here
   GITHUB_WEBHOOK_SECRET=your_webhook_secret_here
   ANTHROPIC_API_KEY=sk-ant-your_anthropic_key_here
   ```

5. **Run the server**
   ```bash
   python main.py
   ```
   
   Or with uvicorn directly:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

## 🔧 Configuration

### GitHub Setup

1. **Create a Personal Access Token**
   - Go to GitHub Settings → Developer settings → Personal access tokens
   - Generate a new token with these scopes:
     - `repo` (all)
     - `read:org`
   - Copy the token and add it to `.env`

2. **Set up Webhook**
   - Go to your repository → Settings → Webhooks → Add webhook
   - Payload URL: `https://your-domain.com/webhook`
   - Content type: `application/json`
   - Secret: (your webhook secret from `.env`)
   - Events: Select "Pull requests"
   - Active: ✅

### Claude AI Setup

1. **Get API Key**
   - Sign up at [console.anthropic.com](https://console.anthropic.com)
   - Create an API key
   - Add it to `.env` as `ANTHROPIC_API_KEY`

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GITHUB_TOKEN` | GitHub Personal Access Token | ✅ | - |
| `GITHUB_WEBHOOK_SECRET` | Webhook secret for security | ⚠️ Recommended | - |
| `ANTHROPIC_API_KEY` | Claude API key | ✅ | - |
| `HOST` | Server host | ❌ | `0.0.0.0` |
| `PORT` | Server port | ❌ | `8000` |
| `DEBUG` | Debug mode | ❌ | `False` |
| `MAX_FILES_TO_ANALYZE` | Max files per PR | ❌ | `20` |
| `MAX_FILE_SIZE_KB` | Max file size | ❌ | `500` |
| `REVIEW_MODEL` | Claude model | ❌ | `claude-3-5-sonnet-20241022` |

## 🚀 Usage

### Local Development

1. Start the server:
   ```bash
   python main.py
   ```

2. Use ngrok to expose your local server:
   ```bash
   ngrok http 8000
   ```

3. Update your GitHub webhook URL to the ngrok URL

4. Create or update a PR to trigger the bot

### Testing

You can test the webhook endpoint manually:

```bash
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -d @test_payload.json
```

### Health Check

```bash
curl http://localhost:8000/health
```

## 📊 Example Review Output

```markdown
## 🤖 Auto-Review-Bot Report

**Overall:** ⚠️ Some issues found that should be addressed.

### 📊 Summary
- **Files Analyzed:** 3
- **Total Issues Found:** 5
- **🔒 Security Issues:** 1
- **📝 Linting Warnings:** 2
- **✨ Quality Improvements:** 2

### 🧠 AI Review

The changes introduce a new feature for user authentication. Overall structure 
is good, but there are some security and quality concerns:

**Positive observations:**
- Clean function naming and structure
- Good use of async/await patterns

**Areas for improvement:**
- Hardcoded credentials should be moved to environment variables
- Consider adding input validation for user data
- The authenticate_user function could benefit from better error handling

### 🔍 Detailed Findings

#### 📄 `auth/login.py`

🚨 **Line 45** [Security]: Potential hardcoded API key detected
  ```
  api_key = "sk-1234567890abcdef"
  ```

⚠️ **Line 78** [Linter]: line too long (125 > 120 characters)

### 💡 Recommendations

- 🔒 **Priority:** Address security issues immediately before merging.
- Move sensitive data to environment variables or a secrets manager.
- Run linters locally (`flake8`, `black`, `isort`) to fix code style issues.

### 📈 Grade: **7.5 / 10**

**Grade Breakdown:**
- Base score: 10.0
- Security issues: -2.0 (1 × 2.0)
- Linting issues: -0.6 (2 × 0.3)

---
*This review was automatically generated by Auto-Review-Bot using AI and static analysis.*
```

## 🛠️ Deployment

### AWS Lambda

1. Package the application:
   ```bash
   pip install -t package -r requirements.txt
   cd package
   zip -r ../deployment.zip .
   cd ..
   zip -g deployment.zip *.py
   ```

2. Create Lambda function with Python 3.9+ runtime

3. Set environment variables in Lambda configuration

4. Add API Gateway trigger

### Docker

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t auto-review-bot .
docker run -p 8000:8000 --env-file .env auto-review-bot
```

### Heroku

```bash
heroku create auto-review-bot
heroku config:set GITHUB_TOKEN=your_token
heroku config:set ANTHROPIC_API_KEY=your_key
git push heroku main
```

## 🧪 Development

### Project Structure

```
Auto-Review-Bot/
├── main.py                 # FastAPI application & webhook handler
├── config.py              # Configuration management
├── github_handler.py      # GitHub API interactions
├── review_engine.py       # Main review orchestration & AI
├── static_analyzer.py     # Static code analysis & linting
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
├── .gitignore            # Git ignore rules
└── README.md             # This file
```

### Adding New Linters

Edit `static_analyzer.py` to add support for new languages:

```python
elif file_ext in ['.js', '.jsx']:
    linter_issues = self._run_eslint(content, filename)
    results["linter_issues"].extend(linter_issues)
```

### Customizing AI Prompts

Edit the prompt in `review_engine.py` → `_get_ai_review()` method to customize Claude's review style.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

MIT License - feel free to use this project for any purpose.

## 🐛 Troubleshooting

### "Invalid signature" error
- Ensure your `GITHUB_WEBHOOK_SECRET` matches the one configured in GitHub
- Check that the webhook is sending the `X-Hub-Signature-256` header

### "Rate limit exceeded"
- GitHub API has rate limits. Consider implementing caching or request throttling
- Use a GitHub App instead of Personal Access Token for higher limits

### AI review fails
- Check your `ANTHROPIC_API_KEY` is valid
- Verify you have sufficient credits/quota
- Check the logs for specific error messages

### Linters not working
- Ensure linting tools are installed: `pip install flake8 pylint black`
- Check that the files are valid Python syntax

## 📞 Support

For issues, questions, or contributions, please open an issue on GitHub.

---

Built with ❤️ using FastAPI, Claude AI, and GitHub APIs

