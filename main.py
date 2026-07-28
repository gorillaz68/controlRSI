import requests
import pandas as pd
import numpy as np
import time

# --- CONFIGURACIÓN ---
SYMBOL = 'BTCUSDT'
INTERVAL = '1h'
TELEGRAM_TOKEN = '8970384160:AAF7DopuR_7ftSrjcHHhSDKeX8Dg8-nqZzA'
TELEGRAM_CHAT_ID = '697116798'

# Lista de endpoints para evitar el Error 451
BINANCE_ENDPOINTS = [
    "https://api.binance.com/api/v3/klines",
    "https://api1.binance.com/api/v3/klines",
    "https://api2.binance.com/api/v3/klines",
    "https://api3.binance.com/api/v3/klines",
    "https://api.binance.us/api/v3/klines"
]

def enviar_alerta_telegram(mensaje):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": mensaje}
    try:
        # Se remueven configuraciones de proxy para servidores estándar
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Error enviando mensaje a Telegram: {e}")

def obtener_datos_binance(symbol, interval, limit=100):
    for endpoint in BINANCE_ENDPOINTS:
        try:
            url = f"{endpoint}?symbol={symbol}&interval={interval}&limit={limit}"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    df = pd.DataFrame(data, columns=[
                        'timestamp', 'open', 'high', 'low', 'close', 'volume',
                        'close_time', 'qav', 'num_trades', 'taker_base_vol', 'taker_quote_vol', 'ignore'
                    ])
                    df['close'] = df['close'].astype(float)
                    return df
            else:
                print(f"Endpoint {endpoint} devolvió estado {response.status_code}. Intentando siguiente...")
        except Exception as e:
            print(f"Error de conexión con {endpoint}: {e}")
            
    return pd.DataFrame()

def calcular_rsi(df, period=14):
    if df.empty or len(df) <= period:
        return None

    delta = df['close'].diff()
    gain = delta.clip(lower=0)
    loss = -1 * delta.clip(upper=0)

    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()

    rs = avg_gain / avg_loss
    rsi_series = 100 - (100 / (1 + rs))
    
    rsi_series = rsi_series.dropna()
    if rsi_series.empty:
        return None

    return rsi_series.iloc[-1]

# --- BUCLE PRINCIPAL ---
print(f"Iniciando monitoreo de RSI para {SYMBOL}...")
enviar_alerta_telegram("🚀 Bot activado con éxito sin restricciones de servidor.")

ultimo_estado = None

while True:
    try:
        df = obtener_datos_binance(SYMBOL, INTERVAL)
        rsi_actual = calcular_rsi(df)

        if rsi_actual is None:
            print("Esperando conexión válida de datos...")
        else:
            rsi_actual = round(rsi_actual, 2)
            print(f"RSI Actual {SYMBOL}: {rsi_actual}")

            if rsi_actual <= 30 and ultimo_estado != 'SOBREVENTA':
                enviar_alerta_telegram(f"🚨 ALERTA BTCUSDT 🚨\nRSI en SOBREVENTA: {rsi_actual} (≤ 30)")
                ultimo_estado = 'SOBREVENTA'
            
            elif rsi_actual >= 70 and ultimo_estado != 'SOBRECOMPRA':
                enviar_alerta_telegram(f"⚠️ ALERTA BTCUSDT ⚠️\nRSI en SOBRECOMPRA: {rsi_actual} (≥ 70)")
                ultimo_estado = 'SOBRECOMPRA'

            elif 49.0 <= rsi_actual <= 51.0 and ultimo_estado != 'NEUTRO':
                enviar_alerta_telegram(f"📊 ALERTA BTCUSDT 📊\nRSI en Nivel Medio: {rsi_actual}")
                ultimo_estado = 'NEUTRO'

            elif 35 < rsi_actual < 65:
                ultimo_estado = None

    except Exception as e:
        print(f"Error en ciclo: {e}")

    time.sleep(60)
