class RequestTCPMessage():
    def __init__(self, data):
        self.type = int.from_bytes(data[:2], 'little')
        self.reserved = int.from_bytes(data[2:4], 'little')
        self.length = int.from_bytes(data[4:8], 'little')
        self.payload = data[8:]

    def get_payload(self):
        return bytearray(self.payload)


class ResponseTCPMessage():
    def __init__(self, type, status, data):
        self.type = type
        self.status = status
        self.length = len(data) if data else 0
        self.payload = data if data else bytes()

    def int_to_bytes(self, value, size=4, byteorder='little'):
        return value.to_bytes(size, byteorder)

    def get_bytes(self):
        return bytearray(self.int_to_bytes(self.type, 2) +\
                         self.int_to_bytes(self.status, 2) +\
                         self.int_to_bytes(self.length) +\
                         self.payload)
