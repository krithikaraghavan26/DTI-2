from flask import Flask, jsonify, send_from_directory
import os
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from config import Config
from models.database import init_db
from services.websocket_service import WebSocketService

from routes.auth import auth_bp
from routes.stocks import stocks_bp
from routes.bookmarks import bookmarks_bp
from routes.historical import historical_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app, origins=Config.CORS_ORIGINS)
    JWTManager(app)
    init_db(app)

    socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

    ws_service = WebSocketService(socketio, update_interval=Config.UPDATE_INTERVAL)

    @socketio.on('connect')
    def handle_connect():
        ws_service.handle_connect()

    @socketio.on('disconnect')
    def handle_disconnect():
        ws_service.handle_disconnect()

    @socketio.on('subscribe')
    def handle_subscribe(data):
        ws_service.handle_subscribe(data)

    app.socketio = socketio
    app.ws_service = ws_service

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(stocks_bp, url_prefix='/api/stocks')
    app.register_blueprint(bookmarks_bp, url_prefix='/api/bookmarks')
    app.register_blueprint(historical_bp, url_prefix='/api/historical')

    @app.route('/api/health')
    def health_check():
        return jsonify({
            'status': 'ok',
            'timestamp': __import__('datetime').datetime.utcnow().isoformat()
        })

    @app.route('/')
    def serve_frontend():
        return send_from_directory(
            os.path.dirname(os.path.abspath(__file__)),
            'marketpulse.html'
        )

    # ── Error handlers so API always returns JSON, never HTML ──
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': 'Internal server error'}), 500

    return app


if __name__ == '__main__':
    app = create_app()
    port = int(os.environ.get("PORT", 5000))
    app.socketio.run(app, host="0.0.0.0", port=port)

    # Create all DB tables before starting
    with app.app_context():
        from models.database import db
        db.create_all()
        print("✅ Database tables ready")

    app.ws_service.start()

    print("🚀 MarketPulse Flask Server starting...")
    print("📡 API:       http://localhost:5000/api")
    print("🔌 WebSocket: ws://localhost:5000")
    print("🌐 Frontend:  http://localhost:5000")

    app.socketio.run(
        app,
        host='0.0.0.0',
        port=5000,
        debug=False   # ← False stops the double-restart that was causing double yfinance fetches
    )
