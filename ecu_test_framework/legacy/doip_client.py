import socket, struct

def frame(ptype, payload):
    return struct.pack(">BBHI", 0x02, 0xFD, ptype, len(payload)) + payload

ECU_IP_ADDR = "172.23.71.217"
print("Connecting to ECU DOIP server at", ECU_IP_ADDR)
s = socket.create_connection((ECU_IP_ADDR, 13400), timeout=3)
print("Connected to ECU DOIP server at", ECU_IP_ADDR)

print("Sending DoIP header...")
# Routing activation: client=0x0e00, activation_type=0x00, reserved=0x00000000
s.sendall(frame(0x0005, b"\x0e\x00\x00\x00\x00\x00\x00"))
print("RX:", s.recv(1024).hex())

# Diagnostic message: src=0x0e00, dst=0x0e80, uds=10 01
s.sendall(frame(0x8001, b"\x0e\x00\x0e\x80\x10\x01"))
print("RX1:", s.recv(1024).hex())
print("RX2:", s.recv(1024).hex())
s.close()
