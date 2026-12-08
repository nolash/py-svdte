class ReceiptBase:


    def __init__(self, cfg):
        self.cfg = cfg


    def probe(self):
        return NotImplementedError()


    def send(self, dte, render=None):
        return NotImplementedError() 
