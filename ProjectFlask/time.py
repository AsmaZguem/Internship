import datetime
import pytz
print(f"System time: {datetime.datetime.now()}")
print(f"CET time: {datetime.datetime.now(pytz.timezone('CET'))}")