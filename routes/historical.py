from flask import Blueprint, request, jsonify
from services.stock_service import StockService
import yfinance as yf
from datetime import datetime, timedelta

historical_bp = Blueprint('historical', __name__, url_prefix='/historical')

@historical_bp.route('/<symbol>', methods=['GET'])
def get_historical(symbol):
    date     = request.args.get('date')
    period   = request.args.get('period', '1mo')
    interval = request.args.get('interval', '1d')
    data     = StockService.get_historical_data(symbol.upper(), date, period, interval)
    if isinstance(data, dict) and 'error' in data:
        return jsonify(data), 404
    return jsonify(data)

@historical_bp.route('/batch', methods=['POST'])
def get_batch_historical():
    body    = request.get_json()
    date    = body.get('date')
    symbols = body.get('symbols', [])

    if not date or not symbols:
        return jsonify({'error': 'Date and symbols required'}), 400

    try:
        target = datetime.strptime(date, '%Y-%m-%d')

        # Fetch 10 days before target to ensure we have previous day data
        start = (target - timedelta(days=10)).strftime('%Y-%m-%d')
        end   = (target + timedelta(days=2)).strftime('%Y-%m-%d')

        raw = yf.download(
            tickers=' '.join(symbols),
            start=start,
            end=end,
            interval='1d',
            auto_adjust=True,
            progress=False,
            threads=True
        )

        if raw.empty:
            return jsonify([]), 200

        # yfinance 1.2.0 — columns are ('Close', 'AAPL') tuples
        available = set(col[1] for col in raw.columns if isinstance(col, tuple))

        results = []
        for symbol in symbols:
            try:
                if symbol not in available:
                    continue

                close  = raw[('Close',  symbol)].dropna()
                open_  = raw[('Open',   symbol)].dropna()
                high   = raw[('High',   symbol)].dropna()
                low    = raw[('Low',    symbol)].dropna()
                volume = raw[('Volume', symbol)].dropna()

                if close.empty:
                    continue

                target_date    = target.date()
                available_dates = [d.date() for d in close.index]

                # Get closest available date on or before target
                past_dates = [d for d in available_dates if d <= target_date]
                if not past_dates:
                    continue

                closest = max(past_dates)
                idx     = available_dates.index(closest)

                price  = float(close.iloc[idx])

                # Use previous trading day for yesterday price
                prev   = float(close.iloc[idx - 1]) if idx > 0 else price
                change = price - prev
                pct    = (change / prev * 100) if prev else 0

                results.append({
                    'id':        symbol.lower().replace('-', 'b'),
                    'symbol':    symbol,
                    'name':      StockService._get_name(symbol),  # ← fixed name
                    'yesterday': round(prev, 2),
                    'price':     round(price, 2),
                    'pct':       round(pct, 2),
                    'chg':       round(change, 2),
                    'vol':       StockService.format_volume(
                                     volume.iloc[idx] if idx < len(volume) else 0),
                    'high':      round(float(high.iloc[idx]) if idx < len(high) else price, 2),
                    'low':       round(float(low.iloc[idx])  if idx < len(low)  else price, 2),
                    'open':      round(float(open_.iloc[idx]) if idx < len(open_) else price, 2),
                    'date':      closest.strftime('%Y-%m-%d'),
                })

            except Exception as e:
                print(f"⚠ Error processing {symbol} for {date}: {e}")
                continue

        return jsonify(results)

    except Exception as e:
        print(f"❌ Batch historical error: {e}")
        return jsonify({'error': str(e)}), 500