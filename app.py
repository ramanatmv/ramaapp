# -*- coding: utf-8 -*-
"""
VitaApp - Main Application Entry Point
Clean architecture with dependency injection
"""

import logging
from flask import Flask
from flask_cors import CORS

from config import get_config
from container import get_container
from api.routes import api_bp

# Initialize configuration
config = get_config()

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.config.from_object(config)

# Enable CORS for API routes
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize container
container = get_container({
    'llm_temperature': config.LLM_TEMPERATURE,
    'llm_max_retries': config.LLM_MAX_RETRIES
})

# Register blueprints
app.register_blueprint(api_bp)

# Import routes (after app creation to avoid circular imports)
from mobile_ui_modern import mobile_route
app.add_url_rule('/mobile', 'mobile_route', mobile_route, methods=['GET', 'POST'])


@app.route('/')
def index():
    """Redirect to mobile interface"""
    from flask import redirect, url_for
    return redirect(url_for('mobile_route'))


@app.route('/health')
def health():
    """Health check"""
    from flask import jsonify
    from datetime import datetime
    return jsonify({
        'status': 'healthy',
        'version': '1.0.0',
        'environment': config.DEBUG and 'development' or 'production',
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    logger.info("=" * 80)
    logger.info("VitaApp Starting")
    logger.info(f"Environment: {'Development' if config.DEBUG else 'Production'}")
    logger.info(f"Debug Mode: {config.DEBUG}")
    logger.info("=" * 80)
    
    app.run(
        host='0.0.0.0',
        port=5008,
        debug=config.DEBUG
    )