# Persona Generator


## Quick Start

### 1. Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) package manager

### 2. Install uv

```bash
pip install uv
```

Or refer to the [uv official documentation](https://docs.astral.sh/uv/#getting-started)

### 3. Create Virtual Environment

```bash
uv venv --python 3.11
source .venv/bin/activate
# Windows: .venv\Scripts\activate
```

### 4. Install Dependencies

```bash
uv sync
```

### 5. Install Chromium

```bash
uvx browser-use install
```

### 6. Configure Environment Variables

Create a `.env` file and add your API key:

```bash
touch .env
```

For Browser Use (recommended):
```
BROWSER_USE_API_KEY=your_api_key_here
```

Get free credits: https://cloud.browser-use.com/new-api-key

Other supported LLMs:
```
# Google Gemini
GOOGLE_API_KEY=your_google_api_key

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Anthropic
ANTHROPIC_API_KEY=your_anthropic_api_key

# DeepSeek
DEEPSEEK_API_KEY=your_deepseek_api_key
```

### 7. Run Example

```bash
uv run xx.py
```

## Common Commands

### Development Environment

```bash
# Create virtual environment
uv venv --python 3.11
source .venv/bin/activate

# Install all dependencies
uv sync

# Install dev dependencies
uv sync --dev

# Add new dependency
uv pip install package_name

# Update all dependencies
uv sync --upgrade
```

### Run Scripts

```bash
# Run Python script
uv run xx.py

# Or run directly after activating virtual environment
python xx.py
```

### Browser Use Related

```bash
# Install Chromium
uvx browser-use install

# Check installed version
python -c "import browser_use; print(browser_use.__version__)"
```

## Resources

- [Browser Use Documentation](https://docs.browser-use.com)
- [Browser Use GitHub](https://github.com/browser-use/browser-use)
- [uv Documentation](https://docs.astral.sh/uv)
- [ChatBrowserUse API](https://cloud.browser-use.com)

## License

MIT
