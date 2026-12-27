from pytse_client import symbols_data
from pytse_client.tsetmc_api import client
from pytse_client.tsetmc_api.closing_price import parse_closing_price_info

missing = ["زاگرس", "شاوان", "وپاسار", "دی", "کاما", "دسبحان"]
all_symbols = symbols_data.symbols_information()
lines = []

for symbol in missing:
    try:
        code = all_symbols[symbol]["index"]
        info = parse_closing_price_info(client.api.call_closing_price_info(code))
        state = info.instrument_state
        title = state.title if state else "نامشخص"
        line = f"{symbol} | وضعیت: {title} | آخرین تاریخ: {info.date} | قیمت پایانی: {info.closing_price}"
    except Exception as error:
        line = f"{symbol} | خطا: {error}"
    print(line)
    lines.append(line)

with open("result2.txt", "w", encoding="utf-8") as file:
    file.write("\n".join(lines))