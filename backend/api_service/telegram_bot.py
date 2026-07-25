# Step 6: Telegram Bot - send messages via Telegram Bot API using httpx
import logging
import httpx
from config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}"


def send_message(text: str, chat_id: str = None, parse_mode: str = "HTML") -> bool:
    """
    Send a text message via Telegram Bot API.

    Args:
        text: Message text (supports HTML formatting)
        chat_id: Telegram chat ID (uses default from config if not provided)
        parse_mode: 'HTML' or 'MarkdownV2'

    Returns:
        True if message sent successfully, False otherwise.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    target_chat = chat_id or settings.TELEGRAM_CHAT_ID

    if not token or not target_chat:
        logger.warning("Telegram not configured - skipping message send")
        return False

    url = f"{TELEGRAM_API.format(token=token)}/sendMessage"
    payload = {
        "chat_id": target_chat,
        "text": text,
        "parse_mode": parse_mode,
        "disable_web_page_preview": True,
    }

    try:
        with httpx.Client(timeout=10) as client:
            response = client.post(url, json=payload)
            data = response.json()

            if data.get("ok"):
                logger.info(f"Telegram message sent to {target_chat}")
                return True
            else:
                logger.error(f"Telegram API error: {data.get('description', 'Unknown error')}")
                return False

    except httpx.TimeoutException:
        logger.error("Telegram API timeout")
        return False
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")
        return False


def send_alert(
    ticker: str,
    alert_type: str,
    message: str,
    price: float = None,
    indicator_value: float = None,
    chat_id: str = None,
) -> bool:
    """
    Send a formatted stock alert via Telegram.

    Alert types: rsi_overbought, rsi_oversold, macd_bullish, macd_bearish,
                 price_drop, price_rise
    """
    emoji_map = {
        "rsi_overbought": "RSI HIGH",
        "rsi_oversold": "RSI LOW",
        "macd_bullish": "MACD UP",
        "macd_bearish": "MACD DOWN",
        "price_drop": "PRICE DROP",
        "price_rise": "PRICE RISE",
    }

    emoji = emoji_map.get(alert_type, "ALERT")

    text = (
        f"STOCK ALERT - {emoji}\n"
        f"\n"
        f"Ticker: {ticker}\n"
        f"Type: {alert_type.replace('_', ' ').title()}\n"
    )

    if price:
        text += f"Price: INR {price:,.2f}\n"
    if indicator_value is not None:
        text += f"Value: {indicator_value:.2f}\n"

    text += f"\n{message}"

    return send_message(text, chat_id)


def send_daily_report(report_text: str, chat_id: str = None) -> bool:
    """Send the daily market summary report via Telegram."""
    return send_message(report_text, chat_id)
