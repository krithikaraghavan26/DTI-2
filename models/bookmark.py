from models.database import db
from datetime import datetime

class Bookmark(db.Model):
    __tablename__ = 'bookmarks'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    stock_symbol = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'stock_symbol', name='unique_user_bookmark'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'symbol': self.stock_symbol,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }