import threading


class RepeatingEventTimer(threading.Timer):
    def __init__(self, interval: float):
        super().__init__(interval, lambda _: None)
        self.interval = interval
        self.event = threading.Event()

    def run(self):
        while not self.finished.wait(self.interval):
            self.event.set()

    def pop(self) -> bool:
        if self.event.is_set():
            self.event.clear()
            return True

        return False
