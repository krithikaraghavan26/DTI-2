import yfinance as yf
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime, timedelta

class StockService:
    DEFAULT_STOCKS = [
        'AAPL', 'GOOGL', 'MSFT', 'TSLA', 'META',
        'AMZN', 'NVDA', 'NFLX', 'JPM', 'V', 'UNH', 'BRK-B'
    ]

    INDIAN_INDICES = [
        ('^BSESN',      'SENSEX'),
        ('^NSEI',       'NIFTY 50'),
        ('^CNXIT',      'NIFTY IT'),
        ('^NSEBANK',    'BANKNIFTY'),
        ('^NSEMDCP50',  'MIDCAP 50'),
    ]

    @staticmethod
    def format_volume(vol) -> str:
        try:
            vol = int(vol)
            if vol >= 1_000_000:
                return f"{vol/1_000_000:.1f}M"
            if vol >= 1_000:
                return f"{vol/1_000:.1f}K"
            return str(vol)
        except:
            return '0'

    @classmethod
    def fetch_stock_data(cls, symbols: List[str] = None) -> List[Dict]:
        symbols = symbols or cls.DEFAULT_STOCKS

        try:
            print(f"📥 Downloading {len(symbols)} stocks via yf.download...")

            raw = yf.download(
                tickers=' '.join(symbols),
                period='5d',
                interval='1d',
                auto_adjust=True,
                progress=False,
                threads=True
            )

            # yfinance 1.2.0 — columns are MultiIndex tuples: ('Close','AAPL')
            # Get all available tickers from columns
            available = set(col[1] for col in raw.columns if isinstance(col, tuple))
            print(f"📊 Available tickers in data: {available}")

            data = []

            for symbol in symbols:
                try:
                    if symbol not in available:
                        print(f"⚠ {symbol} not in downloaded data")
                        continue

                    close  = raw[('Close',  symbol)].dropna()
                    high   = raw[('High',   symbol)].dropna()
                    low    = raw[('Low',    symbol)].dropna()
                    open_  = raw[('Open',   symbol)].dropna()
                    volume = raw[('Volume', symbol)].dropna()

                    if close.empty:
                        print(f"⚠ No close data for {symbol}")
                        continue

                    price  = float(close.iloc[-1])
                    prev   = float(close.iloc[-2]) if len(close) >= 2 else price
                    change = price - prev
                    pct    = (change / prev * 100) if prev else 0

                    data.append({
                        'id':        symbol.lower().replace('-', 'b').replace('.', '-'),
                        'symbol':    symbol,
                        'name':      cls._get_name(symbol),
                        'yesterday': round(prev, 2),
                        'price':     round(price, 2),
                        'pct':       round(pct, 2),
                        'chg':       round(change, 2),
                        'vol':       cls.format_volume(volume.iloc[-1] if not volume.empty else 0),
                        'high':      round(float(high.iloc[-1])  if not high.empty  else price, 2),
                        'low':       round(float(low.iloc[-1])   if not low.empty   else price, 2),
                        'open':      round(float(open_.iloc[-1]) if not open_.empty else price, 2),
                    })

                except Exception as e:
                    print(f"⚠ Error processing {symbol}: {e}")
                    continue

            if data:
                print(f"✅ Successfully fetched {len(data)} stocks (LIVE 🟢)")
                return data
            else:
                print("⚠ No live data fetched, using fallback")
                return cls._get_fallback_data()

        except Exception as e:
            print(f"❌ fetch_stock_data failed: {e}")
            return cls._get_fallback_data()

    @classmethod
    def fetch_indian_indices(cls) -> List[Dict]:
        try:
            symbols = [s[0] for s in cls.INDIAN_INDICES]

            raw = yf.download(
                tickers=' '.join(symbols),
                period='5d',
                interval='1d',
                auto_adjust=True,
                progress=False,
                threads=True
            )

            available = set(col[1] for col in raw.columns if isinstance(col, tuple))

            indices = []
            for symbol, name in cls.INDIAN_INDICES:
                try:
                    if symbol not in available:
                        print(f"⚠ Index {symbol} not available")
                        continue

                    close = raw[('Close', symbol)].dropna()

                    if close.empty:
                        continue

                    price  = float(close.iloc[-1])
                    prev   = float(close.iloc[-2]) if len(close) >= 2 else price
                    change = price - prev
                    pct    = (change / prev * 100) if prev else 0

                    indices.append({
                        'name':          name,
                        'value':         f"{price:,.2f}",
                        'change':        f"{change:+.2f}",
                        'changePercent': f"{pct:+.2f}%",
                        'up':            pct >= 0
                    })

                except Exception as e:
                    print(f"⚠ Error processing index {symbol}: {e}")

            return indices if indices else cls._get_fallback_indices()

        except Exception as e:
            print(f"❌ fetch_indian_indices failed: {e}")
            return cls._get_fallback_indices()

    @classmethod
    def get_historical_data(cls, symbol: str, date: Optional[str] = None,
                            period: str = '1mo', interval: str = '1d') -> Dict:
        try:
            ticker = yf.Ticker(symbol)

            if date:
                target = datetime.strptime(date, '%Y-%m-%d')
                start  = target - timedelta(days=7)
                end    = target + timedelta(days=2)

                hist = ticker.history(start=start, end=end, interval='1d')
                hist = hist.dropna(subset=['Close'])

                target_data = hist[hist.index.date == target.date()]
                row = target_data.iloc[0] if not target_data.empty else (
                      hist.iloc[-1] if not hist.empty else None)

                if row is None:
                    return {'error': 'No data available'}

                return {
                    'symbol': symbol,
                    'date':   row.name.strftime('%Y-%m-%d'),
                    'open':   round(float(row['Open']), 2),
                    'high':   round(float(row['High']), 2),
                    'low':    round(float(row['Low']), 2),
                    'close':  round(float(row['Close']), 2),
                    'volume': int(row['Volume']),
                }
            else:
                hist = ticker.history(period=period, interval=interval)
                hist = hist.dropna(subset=['Close'])
                return [
                    {
                        'date':   idx.strftime('%Y-%m-%d'),
                        'open':   round(float(row['Open']), 2),
                        'high':   round(float(row['High']), 2),
                        'low':    round(float(row['Low']), 2),
                        'close':  round(float(row['Close']), 2),
                        'volume': int(row['Volume']),
                    }
                    for idx, row in hist.iterrows()
                ]

        except Exception as e:
            print(f"❌ get_historical_data error: {e}")
            return {'error': str(e)}

    @classmethod
    def search_stocks(cls, query: str) -> List[Dict]:
        try:
            ticker = yf.Ticker(query)
            hist = ticker.history(period='1d')
            if not hist.empty:
                return [{'symbol': query.upper(), 'name': query.upper()}]
            return []
        except:
            return []

    @staticmethod
    def _get_name(symbol: str) -> str:
        names = {
            'AAPL':  'Apple Inc.',
            'GOOGL': 'Alphabet Inc.',
            'MSFT':  'Microsoft Corporation',
            'TSLA':  'Tesla Inc.',
            'META':  'Meta Platforms',
            'AMZN':  'Amazon.com Inc.',
            'NVDA':  'NVIDIA Corp.',
            'NFLX':  'Netflix Inc.',
            'JPM':   'JPMorgan Chase',
            'V':     'Visa Inc.',
            'UNH':   'UnitedHealth Group',
            'BRK-B': 'Berkshire Hathaway',
        }
        return names.get(symbol, symbol)

    @classmethod
    def _get_fallback_data(cls) -> List[Dict]:
        return [
            {'id':'aapl', 'symbol':'AAPL', 'name':'Apple Inc.',           'yesterday':229.15,'price':232.45,'pct':1.44, 'chg':3.30,  'vol':'58.3M'},
            {'id':'googl','symbol':'GOOGL','name':'Alphabet Inc.',         'yesterday':175.80,'price':173.25,'pct':-1.45,'chg':-2.55, 'vol':'19.4M'},
            {'id':'msft', 'symbol':'MSFT', 'name':'Microsoft Corporation', 'yesterday':420.30,'price':428.65,'pct':1.99, 'chg':8.35,  'vol':'22.1M'},
            {'id':'tsla', 'symbol':'TSLA', 'name':'Tesla Inc.',            'yesterday':238.50,'price':235.20,'pct':-1.38,'chg':-3.30, 'vol':'102.7M'},
            {'id':'meta', 'symbol':'META', 'name':'Meta Platforms',        'yesterday':502.10,'price':515.75,'pct':2.72, 'chg':13.65, 'vol':'15.8M'},
            {'id':'amzn', 'symbol':'AMZN', 'name':'Amazon.com Inc.',       'yesterday':192.45,'price':189.80,'pct':-1.38,'chg':-2.65, 'vol':'35.6M'},
            {'id':'nvda', 'symbol':'NVDA', 'name':'NVIDIA Corp.',          'yesterday':837.29,'price':875.40,'pct':4.55, 'chg':38.11, 'vol':'44.2M'},
            {'id':'nflx', 'symbol':'NFLX', 'name':'Netflix Inc.',          'yesterday':705.12,'price':697.50,'pct':-1.08,'chg':-7.62, 'vol':'5.2M'},
            {'id':'jpm',  'symbol':'JPM',  'name':'JPMorgan Chase',        'yesterday':209.05,'price':210.55,'pct':0.72, 'chg':1.50,  'vol':'8.9M'},
            {'id':'v',    'symbol':'V',    'name':'Visa Inc.',              'yesterday':290.92,'price':290.10,'pct':-0.28,'chg':-0.82, 'vol':'6.7M'},
            {'id':'unh',  'symbol':'UNH',  'name':'UnitedHealth Group',    'yesterday':510.05,'price':520.00,'pct':1.95, 'chg':9.95,  'vol':'3.1M'},
            {'id':'brkb', 'symbol':'BRK-B','name':'Berkshire Hathaway',    'yesterday':410.45,'price':411.80,'pct':0.33, 'chg':1.35,  'vol':'3.4M'},
        ]

    @classmethod
    def _get_fallback_indices(cls) -> List[Dict]:
        return [
            {'name':'SENSEX',   'value':'73,847.15','change':'+502.30','changePercent':'+0.68%','up':True},
            {'name':'NIFTY 50', 'value':'22,402.40','change':'-214.85','changePercent':'-0.95%','up':False},
            {'name':'NIFTY IT', 'value':'34,521.10','change':'+483.20','changePercent':'+1.42%','up':True},
            {'name':'BANKNIFTY','value':'48,120.35','change':'-183.50','changePercent':'-0.38%','up':False},
            {'name':'MIDCAP 50','value':'13,890.45','change':'+61.20', 'changePercent':'+0.44%','up':True},
        ]