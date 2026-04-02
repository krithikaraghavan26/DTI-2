from flask import Blueprint, jsonify
from services.stock_service import StockService

stocks_bp = Blueprint('stocks', __name__, url_prefix='/stocks')

@stocks_bp.route('/all', methods=['GET'])
def get_all_stocks():
    """Get all stocks with current data"""
    data = StockService.fetch_stock_data()
    return jsonify(data)

@stocks_bp.route('/<symbol>', methods=['GET'])
def get_stock(symbol):
    """Get specific stock data"""
    data = StockService.fetch_stock_data([symbol.upper()])
    if data:
        return jsonify(data[0])
    return jsonify({'error': 'Stock not found'}), 404

@stocks_bp.route('/search/<query>', methods=['GET'])
def search_stocks(query):
    """Search stocks"""
    results = StockService.search_stocks(query)
    return jsonify(results)

@stocks_bp.route('/indices/indian', methods=['GET'])
def get_indian_indices():
    """Get Indian market indices"""
    indices = StockService.fetch_indian_indices()
    return jsonify(indices)