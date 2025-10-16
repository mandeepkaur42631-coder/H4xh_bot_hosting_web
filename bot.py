
print("Example bot started. This is where your bot code runs.")
import time
try:
    while True:
        print("Bot heartbeat:", time.time())
        time.sleep(10)
except KeyboardInterrupt:
    print("Bot stopped")
