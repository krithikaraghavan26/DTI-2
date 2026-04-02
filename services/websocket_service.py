from flask_socketio import SocketIO, emit
from services.stock_service import StockService
import threading
import time

class WebSocketService:
    def __init__(self, socketio: SocketIO, update_interval: int = 30):
        self.socketio = socketio
        self.running = False
        self.thread = None
        self.last_stock_data = []
        self.last_indices_data = []
        self.update_interval = update_interval  # seconds
        self.iteration = 0

    def start(self):
        if not self.running:
            self.running = True
            # Pre-fetch once before loop starts so first connect gets data
            self._fetch_and_cache()
            self.thread = threading.Thread(target=self._update_loop)
            self.thread.daemon = True
            self.thread.start()
            print("✅ WebSocket update service started")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()

    def _fetch_and_cache(self):
        """Fetch fresh data and store in cache"""
        try:
            print("🔄 Fetching stock data from yfinance...")
            self.last_stock_data = StockService.fetch_stock_data()
            print(f"✅ Fetched {len(self.last_stock_data)} stocks")
        except Exception as e:
            print(f"❌ Error fetching stocks: {e}")

        # Fetch indices every 3rd iteration (every 90s)
        if self.iteration % 3 == 0:
            try:
                self.last_indices_data = StockService.fetch_indian_indices()
                print(f"✅ Fetched {len(self.last_indices_data)} indices")
            except Exception as e:
                print(f"❌ Error fetching indices: {e}")

    def _update_loop(self):
        """Background loop — fetch then broadcast"""
        while self.running:
            time.sleep(self.update_interval)
            self.iteration += 1

            self._fetch_and_cache()

            # Broadcast stocks to all connected clients
            if self.last_stock_data:
                self.socketio.emit('stock_update', {
                    'type': 'stockUpdate',
                    'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    'data': self.last_stock_data
                }, namespace='/')

            # Broadcast indices
            if self.last_indices_data:
                self.socketio.emit('indices_update', {
                    'type': 'indicesUpdate',
                    'data': self.last_indices_data
                }, namespace='/')

    def handle_connect(self):
        """Send cached data immediately on connect"""
        print('✅ Client connected')
        if self.last_stock_data:
            emit('stock_update', {
                'type': 'stockUpdate',
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'data': self.last_stock_data
            })
        if self.last_indices_data:
            emit('indices_update', {
                'type': 'indicesUpdate',
                'data': self.last_indices_data
            })

    def handle_disconnect(self):
        print('❌ Client disconnected')

    def handle_subscribe(self, data):
        stocks = data.get('stocks', [])
        print(f"📋 Client subscribed to: {stocks}")
        emit('subscribed', {'stocks': stocks})