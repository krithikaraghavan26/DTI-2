from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.bookmark import Bookmark

bookmarks_bp = Blueprint('bookmarks', __name__, url_prefix='/bookmarks')

@bookmarks_bp.route('/', methods=['GET'])
@jwt_required()
def get_bookmarks():
    """Get user's bookmarks"""
    user_id = get_jwt_identity()
    bookmarks = Bookmark.query.filter_by(user_id=user_id).all()
    return jsonify([b.stock_symbol for b in bookmarks])

@bookmarks_bp.route('/', methods=['POST'])
@jwt_required()
def add_bookmark():
    """Add a bookmark"""
    user_id = get_jwt_identity()
    symbol = request.json.get('symbol', '').upper()
    
    if not symbol:
        return jsonify({'error': 'Symbol required'}), 400
    
    # Check if exists
    existing = Bookmark.query.filter_by(user_id=user_id, stock_symbol=symbol).first()
    if existing:
        return jsonify({'error': 'Already bookmarked'}), 409
    
    bookmark = Bookmark(user_id=user_id, stock_symbol=symbol)
    db.session.add(bookmark)
    db.session.commit()
    
    return jsonify({'success': True, 'symbol': symbol}), 201

@bookmarks_bp.route('/<symbol>', methods=['DELETE'])
@jwt_required()
def remove_bookmark(symbol):
    """Remove a bookmark"""
    user_id = get_jwt_identity()
    
    bookmark = Bookmark.query.filter_by(user_id=user_id, stock_symbol=symbol.upper()).first()
    if not bookmark:
        return jsonify({'error': 'Bookmark not found'}), 404
    
    db.session.delete(bookmark)
    db.session.commit()
    
    return jsonify({'success': True, 'symbol': symbol.upper()})

@bookmarks_bp.route('/toggle', methods=['POST'])
@jwt_required()
def toggle_bookmark():
    """Toggle bookmark status"""
    user_id = get_jwt_identity()
    symbol = request.json.get('symbol', '').upper()
    
    if not symbol:
        return jsonify({'error': 'Symbol required'}), 400
    
    existing = Bookmark.query.filter_by(user_id=user_id, stock_symbol=symbol).first()
    
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'bookmarked': False, 'symbol': symbol})
    else:
        bookmark = Bookmark(user_id=user_id, stock_symbol=symbol)
        db.session.add(bookmark)
        db.session.commit()
        return jsonify({'bookmarked': True, 'symbol': symbol}), 201