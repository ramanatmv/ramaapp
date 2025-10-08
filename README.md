# VitaApp - AI-Powered Wellness Coach

VitaApp is an intelligent wellness coaching platform that creates personalized training plans using advanced AI. The app combines running training, nutrition guidance, strength training, and mindfulness practices into comprehensive wellness programs.

## 🌟 Features

- **AI-Generated Training Plans**: LLM-powered personalized running programs
- **Integrated Wellness**: Nutrition, strength training, and mindfulness guidance
- **Medical Screening**: Built-in safety assessments and risk evaluation
- **Mobile-First Design**: Responsive interface optimized for mobile devices
- **Session Management**: Save and confirm training plans
- **Multi-Agent Architecture**: Specialized AI agents for different aspects

## 🏃‍♂️ Plan Types

- **Athletic Goals**: Half marathon (1:30-3:00), Marathon (4:00-5:30)
- **Fitness Goals**: Base fitness building, weight loss, endurance
- **Daily Programs**: Individual and group wellness routines

## 🧠 Architecture

### Core Components

- **Unified Pipeline**: LLM-only plan generation with robust JSON parsing
- **Scientific Context Agent**: Evidence-based training principles
- **Medical Screening**: Risk assessment and safety recommendations
- **Session Manager**: Plan storage and confirmation workflow
- **Multi-Agent Runner**: Intelligent routing and plan coordination

### AI Models

- **Primary LLM**: Google Gemini 2.0 Flash for plan generation
- **Fallback-Free**: Strict LLM-only operation with no static templates
- **JSON Repair**: Advanced parsing with automatic error correction

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Google Gemini API key
- Virtual environment (recommended)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/vitaapp.git
   cd vitaapp
   ```

2. Create virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

5. Run the application:
   ```bash
   python app.py
   ```

### Environment Variables

```env
GOOGLE_API_KEY=your_gemini_api_key_here
FLASK_ENV=development
LOG_LEVEL=INFO
```

## 📱 Usage

1. Visit `http://localhost:5008` in your browser
2. Select "New User" and fill out your profile
3. Choose your wellness goals (running, nutrition, strength, mindfulness)
4. Select a training plan category and duration
5. Generate your personalized plan
6. Confirm and save your plan

## 🔧 Development

### Project Structure

```
vitaapp/
├── app.py                    # Flask application entry point
├── unified_pipeline.py       # Main AI pipeline (LLM-only)
├── mobile_ui_modern.py      # Mobile interface
├── multi_agent_runner.py    # Agent workflow orchestration
├── session_manager.py       # Session and plan storage
├── medical_screening.py     # Safety assessments
├── scientific_context_agent.py  # Training science
├── llm_service.py           # LLM interface wrapper
├── adapters/                # External service adapters
├── domain/                  # Core business models
├── presentation/            # UI formatters
└── services/                # External services (MCP servers)
```

### Key Principles

- **LLM-Only**: No static plan templates or fallback generation
- **Scientific**: Evidence-based training recommendations
- **Safety-First**: Medical screening and risk assessment
- **Mobile-Optimized**: Responsive design for all devices

### Running Tests

```bash
pytest
```

### Code Quality

```bash
# Type checking
mypy .

# Linting
flake8 .

# Formatting
black .
```

## 🛡️ Safety Features

- Medical risk screening with contraindication detection
- Progressive volume increases with safety caps
- Age and fitness level appropriate recommendations
- Professional referral system for high-risk users

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

For support, email support@vitaapp.com or create an issue on GitHub.

## 🙏 Acknowledgments

- Google Gemini API for AI capabilities
- Scientific training research and methodologies
- Open source Python ecosystem
